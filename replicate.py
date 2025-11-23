import boto3
from google.cloud import storage
from google.oauth2 import service_account
from botocore.exceptions import ClientError
from settings import settings
from config import (
    AWS_ACCESS_KEY_ID,
    AWS_SECRET_ACCESS_KEY,
    AWS_REGION,
    GCP_BUCKET_NAME,
    GCP_CREDENTIALS,
)
from utils import retry

# Create a S3 client connection
s3 = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION,
)

# Initialize GCS client
credentials = service_account.Credentials.from_service_account_info(GCP_CREDENTIALS)
storage_client = storage.Client(
    credentials=credentials, project=GCP_CREDENTIALS["project_id"]
)
bucket = storage_client.bucket(GCP_BUCKET_NAME)


@retry(settings["max_retries"], settings["initial_delay"], settings["backoff_factor"])
def replicate_object(s3_bucket, s3_key):
    blob = bucket.blob(s3_key)
    # ensuring to not upload duplicate objects
    if blob.exists():
        print(f"[INFO] File {s3_key} already exists in GCS, skipping...")
        # reload metadata to ensure properties like `size` are populated
        try:
            blob.reload()
        except Exception:
            # if fails returning default values
            return {
                "already_exists": True,
                "bucket": blob.bucket.name,
                "path": blob.name,
                "size": getattr(blob, "size", None),
            }
        return {
            "already_exists": True,
            "bucket": blob.bucket.name,
            "path": blob.name,
            "size": blob.size,
        }
    try:
        # download obj from s3
        obj = s3.get_object(Bucket=s3_bucket, Key=s3_key)
        body = obj["Body"]

        # upload to gcp buckets
        blob.upload_from_file(body)
        # reload metadata after upload so size and other attrs are available
        try:
            blob.reload()
        except Exception:
            pass
        print(f"[SUCCESS] Replicated {s3_key} from S3 -> GCS")
        return {
            "already_exists": False,
            "bucket": blob.bucket.name,
            "path": blob.name,
            "size": getattr(blob, "size", None),
        }
    except ClientError as e:
        print(f"[ERROR] AWS S3 error: {e}")
        raise e
    except Exception as e:
        print(f"[ERROR] Replication failed: {e}")
        raise e
