import logging

from fastapi import HTTPException
from google.genai import errors as genai_errors

log = logging.getLogger("app.generation")

RETRYABLE = {429, 500, 502, 503, 504}

BUSY_MESSAGE = (
    "The AI service is busy right now. This did not use any of your daily messages. "
    "Please try again in a minute."
)

class GenerationBusy(Exception):
    pass

def is_transient(error: Exception) -> bool:
    if isinstance(error, genai_errors.APIError):
        return error.code in RETRYABLE
    return isinstance(error, (OSError, TimeoutError))

def is_missing_model(error: Exception) -> bool:
    return isinstance(error, genai_errors.APIError) and error.code == 404

def http_error(error: Exception, task: str) -> HTTPException:
    if isinstance(error, GenerationBusy) or is_transient(error):
        log.warning("%s unavailable: %s", task, error)
        return HTTPException(status_code=503, detail=BUSY_MESSAGE)
    log.error("%s failed", task, exc_info=error)
    return HTTPException(status_code=500, detail=f"{task} failed. Please try again.")
