import secrets

from fastapi import Request
from fastapi.responses import JSONResponse

from app import config

async def require_key(request: Request, call_next):
    path = request.url.path.rstrip("/")

    if (
        not config.APP_PASSWORD
        or request.method == "OPTIONS"
        or path.endswith("/health")
        or path in ("", "/api")
    ):
        return await call_next(request)

    supplied = request.headers.get("x-access-key") or request.query_params.get("key") or ""

    if not secrets.compare_digest(supplied.encode(), config.APP_PASSWORD.encode()):
        return JSONResponse({"detail": "Access key required."}, status_code=401)

    return await call_next(request)