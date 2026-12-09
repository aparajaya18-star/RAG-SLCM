import secrets

from fastapi import Request
from fastapi.responses import JSONResponse

from app import config

def user_for_key(key: str):
    match = None
    for known, name in config.USERS.items():
        if secrets.compare_digest(key.encode(), known.encode()):
            match = name
    return match

async def require_key(request: Request, call_next):
    path = request.url.path.rstrip("/")
    request.state.user = None

    if request.method == "OPTIONS" or path.endswith("/health") or path in ("", "/api"):
        return await call_next(request)

    if not config.USERS:
        request.state.user = config.DEFAULT_OWNER
        return await call_next(request)

    supplied = request.headers.get("x-access-key") or request.query_params.get("key") or ""
    user = user_for_key(supplied)

    if user is None:
        return JSONResponse({"detail": "Access key required."}, status_code=401)

    request.state.user = user
    return await call_next(request)
