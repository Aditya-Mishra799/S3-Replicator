import os
from dotenv import load_dotenv
import json
load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION")

GCP_BUCKET_NAME = os.getenv("GCP_BUCKET_NAME")
GCP_SERVICE_ACCOUNT_JSON = os.getenv("GCP_SERVICE_ACCOUNT_JSON")

if not all([AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_REGION, GCP_BUCKET_NAME, GCP_SERVICE_ACCOUNT_JSON]):
     raise EnvironmentError("Missing required environment variables, please add them")

# NOTE : IN .env add the complete json inside single quote string, here we will parse it to get the gcp creds
# Convert JSON string to dict
GCP_CREDENTIALS = json.loads(GCP_SERVICE_ACCOUNT_JSON)