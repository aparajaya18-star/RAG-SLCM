from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import config
from app.db import get_db
from app.models import AuthToken
from app.security import hash_token, user_for_key

def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

def is_guest(user: str) -> bool:
    return user.startswith("guest-")

def token_of(request: Request) -> str:
    return request.headers.get("x-access-key") or request.query_params.get("key") or ""

def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"

def current_user(request: Request, db: Session = Depends(get_db)) -> str:
    token = token_of(request)

    if token:
        legacy = user_for_key(token)
        if legacy:
            return legacy
        row = db.get(AuthToken, hash_token(token))
        if row is not None and row.expires_at > utcnow():
            return row.owner

    if config.AUTH_DISABLED and not config.USERS:
        return config.DEFAULT_OWNER

    raise HTTPException(status_code=401, detail="Sign in required.")

def quota_key(request: Request, user: str = Depends(current_user)) -> str:
    return f"ip:{client_ip(request)}" if is_guest(user) else user

def owned(db, model, item_id, user: str):
    item = db.get(model, item_id)
    return item if item is not None and item.owner == user else None
