# S3 -> GCS Replicator

**The service assumes idempotency based on the S3 object key (i.e. the `s3_key`).**

This repository implements a lightweight event-driven replication worker that copies objects from AWS S3 to Google Cloud Storage (GCS). It's intended as a simple, production-minded example suitable for Cloud / Backend / Data engineers.

---

**What this service does**

- Exposes an HTTP POST endpoint `/v1/replicate` which accepts a JSON body `{ "s3_bucket": "source-bucket-name", "s3_key": "path/to/file.csv" }`.
- Streams an object from S3 using `boto3` (memory-efficient StreamingBody) and uploads that stream to a pre-configured GCS bucket using `google-cloud-storage`.
- Performs a basic idempotency check: if the object already exists in GCS at the same path (the `s3_key`), it will skip upload.
- Uses a small retry decorator to reattempt transient errors.

---

**Security & IAM requirements**

- AWS: The IAM user whose AWS access key/secret you configure must have the managed policy `AmazonS3ReadOnlyAccess`. This grants read access required to call `GetObject` and list/read metadata.

- GCP: Create a GCP Service Account and grant it the role **Storage Object Admin** (`roles/storage.objectAdmin`) on the target bucket (or project) so the service can write objects and manage metadata.

---

**Files & Project Structure**

- `app.py` — FastAPI application and HTTP endpoints. The `/v1/replicate` endpoint runs the replication logic.
- `replicate.py` — Core replication logic. Uses `boto3` to stream from S3 and `google-cloud-storage` to upload to GCS. Performs idempotency check (`blob.exists()`) and reloads metadata to return size.
- `config.py` — Loads configuration and credentials from environment variables (via `python-dotenv` if present).
- `settings.py` — Small dict to configure retry: `max_retries`, `initial_delay`, `backoff_factor`.
- `utils.py` — `retry` decorator with exponential backoff.
- `models/replicate_request.py` — Pydantic model for the endpoint input.
- `requirements.txt` — Python dependencies.

---

**Environment / .env**

This project expects configuration through environment variables. You can place them in a `.env` file in the repository root (the project already uses `python-dotenv` to load `.env` when available).

Minimal variables required:

- `AWS_ACCESS_KEY_ID` — IAM user access key id
- `AWS_SECRET_ACCESS_KEY` — IAM user secret
- `AWS_REGION` — AWS region of the S3 bucket (e.g. `us-east-1`)
- `GCP_BUCKET_NAME` — Target GCS bucket name
- `GCP_SERVICE_ACCOUNT_JSON` — The GCP service account JSON document as a single-line string (JSON encoded). Example in `.env`:

  GCP_SERVICE_ACCOUNT_JSON='{"type": "service_account", "project_id": "my-project", "private_key_id": "...", "private_key": "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n", "client_email": "...@...iam.gserviceaccount.com", "client_id": "...", "auth_uri": "...", "token_uri": "...", "auth_provider_x509_cert_url": "...", "client_x509_cert_url": "..." }'

`.env.example` (example):

```
AWS_ACCESS_KEY_ID=YOUR_AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY=YOUR_AWS_SECRET_ACCESS_KEY
AWS_REGION=us-east-1
GCP_BUCKET_NAME=your-gcp-bucket
# Full service-account JSON as a single-line string. See notes above.
GCP_SERVICE_ACCOUNT_JSON='{"type": "service_account", ... }'
```

---

**Install & Run (local)**

It is recommended to run inside a virtual environment.

Windows PowerShell example:

```powershell
python -m venv .venv
# PowerShell activation
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt

# Run server (development)
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

On Unix/macOS use `source .venv/bin/activate` to activate the venv.

---

**Endpoint examples**

Health check:

```bash
curl http://localhost:8000/healthz
```

Replicate object (example):

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"s3_bucket":"my-source-bucket","s3_key":"path/to/file.csv"}' \
  http://localhost:8000/v1/replicate
```

Response JSON (example when uploaded):

```json
{
  "status": "success",
  "file": "path/to/file.csv",
  "already_exists": false,
  "bucket": "your-gcp-bucket",
  "path": "path/to/file.csv",
  "size": 12345
}
```

When a file already exists you'll get `"already_exists": true` and the returned `size` if available.

---

**Idempotency and error handling (design notes)**

- The assignment description left idempotency somewhat ambiguous. **I assumed idempotency by S3 key** — i.e., the `s3_key` path in GCS is the unique identifier. If the same `s3_key` is seen again, the service will check whether a blob exists in GCS and skip upload if it does.

- Retry: The simple `retry` decorator performs exponential backoff. By default it retries on any Exception (configurable). You can tune `settings.py` to change `max_retries`, `initial_delay`, and `backoff_factor`.

  Example `settings.py` (already provided):

  ```python
  settings = {
      "max_retries": 3,
      "initial_delay": 2,
      "backoff_factor": 2,
  }
  ```

---

**Sequence diagram (simple ASCII)**

Client -> HTTP POST /v1/replicate
HTTP Server(app) -> run_in_threadpool -> replicate_object
replicate_object -> S3 (GetObject stream)
replicate_object -> GCS (upload_from_file using streamed body)
GCS -> returns success
replicate_object -> return result -> HTTP Server -> Client

---
