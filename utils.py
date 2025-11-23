import time
import functools

#  this decorator will retry to download the object with exponential backoff
# exceptions are the exception we should except and retry (allowed exceptions) else throw error
# throw error if attempts are exhausted

def retry(
    max_attempts=3,
    initial_delay=2,
    backoff_factor=2,
    exceptions=(Exception,),
    max_delay=None,
):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts:
                        raise
                    print(f"[WARN] Attempt {attempt} failed: {e}. Retrying in {delay} seconds...")
                    time.sleep(delay)
                    delay *= backoff_factor
                    if max_delay is not None:
                        delay = min(max_delay, delay) 
        return wrapper
    return decorator