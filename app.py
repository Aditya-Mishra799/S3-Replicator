from fastapi import FastAPI, HTTPException
from replicate import replicate_object
from starlette.concurrency import run_in_threadpool
import time
from models.replicate_request import ReplicateRequest

app = FastAPI(title="S3 to GCP Replicator")
start_time = time.time()


@app.get("/healthz")
def health_check():
    return {
        "status": "ok",
        "uptime_seconds": int(time.time() - start_time),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }


@app.get("/")
def greet():
    return {"message": "Server is running... :)"}


@app.post("/v1/replicate")
async def replicate(request: ReplicateRequest):
    try:
        # run it in a threadpool so the event loop isn't blocked, allowing multiple reqs
        result = await run_in_threadpool(replicate_object, request.s3_bucket, request.s3_key)
        return {"status": "success", "file": request.s3_key, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
