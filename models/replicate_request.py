from pydantic import BaseModel
# Request model
class ReplicateRequest(BaseModel):
    s3_bucket: str
    s3_key: str