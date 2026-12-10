import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import config
from app.access import client_ip, current_user, is_guest, token_of, utcnow
from app.db import get_db
from app.guests import purge_guests, wipe_owner
from app.models import AuthToken, User
from app.security import (
    DUMMY_HASH, USERNAME, check_password, hash_password, hash_token,
    is_reserved, limiter, new_token
)

router = APIRouter(prefix="/auth", tags=["auth"])

HOUR, FIFTEEN_MINUTES = 3600, 900

class Credentials(BaseModel):
    username: str
    password: str

def issue(db: Session, owner: str, guest: bool):
    lifetime = timedelta(hours=config.GUEST_HOURS) if guest else timedelta(days=config.TOKEN_DAYS)
    token = new_token()
    db.add(AuthToken(
        token_hash=hash_token(token),
        owner=owner,
        guest=guest,
        expires_at=utcnow() + lifetime
    ))
    db.commit()
    return {"token": token, "user": owner, "guest": guest}

def throttle(key: str, limit: int, window: int, message: str):
    if limiter.count(key, window) >= limit:
        raise HTTPException(status_code=429, detail=message)

@router.get("/config")
def auth_config():
    return {
        "limit": config.DAILY_LIMIT,
        "guest_limit": config.GUEST_LIMIT,
        "guest_hours": config.GUEST_HOURS,
        "max_docs": config.MAX_DOCS,
        "guest_docs": config.GUEST_DOCS,
        "open": config.AUTH_DISABLED and not config.USERS
    }

@router.post("/register")
def register(body: Credentials, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    throttle(f"register:{ip}", 10, HOUR, "Too many sign-ups from this network. Try again later.")

    username = body.username.strip().lower()
    if not USERNAME.match(username):
        raise HTTPException(
            status_code=422,
            detail="Usernames are 3 to 32 characters: letters, numbers, hyphens and underscores."
        )
    if not 8 <= len(body.password) <= 128:
        raise HTTPException(status_code=422, detail="Passwords need 8 to 128 characters.")
    if is_reserved(username) or db.scalar(select(User.id).where(User.username == username)):
        raise HTTPException(status_code=409, detail="That username is taken.")

    db.add(User(username=username, password_hash=hash_password(body.password)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That username is taken.")

    limiter.hit(f"register:{ip}")
    return issue(db, username, guest=False)

@router.post("/login")
def login(body: Credentials, request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    username = body.username.strip().lower()
    pair, network = f"login:{ip}:{username}", f"login:{ip}"
    message = "Too many attempts. Try again in a few minutes."
    throttle(pair, 5, FIFTEEN_MINUTES, message)
    throttle(network, 30, FIFTEEN_MINUTES, message)

    valid = False
    if username in set(config.USERS.values()):
        valid = any(
            secrets.compare_digest(body.password.encode(), key.encode())
            for key, name in config.USERS.items() if name == username
        )
    else:
        user = db.scalar(select(User).where(User.username == username))
        valid = check_password(body.password, user.password_hash if user else DUMMY_HASH) and user is not None

    if not valid:
        limiter.hit(pair)
        limiter.hit(network)
        raise HTTPException(status_code=401, detail="Wrong username or password.")

    limiter.clear(pair)
    return issue(db, username, guest=False)

@router.post("/guest")
def guest(request: Request, db: Session = Depends(get_db)):
    ip = client_ip(request)
    throttle(f"guest:{ip}", 10, HOUR, "Too many guest sessions from this network. Try again later.")
    limiter.hit(f"guest:{ip}")
    purge_guests(db)
    return issue(db, f"guest-{secrets.token_hex(5)}", guest=True)

@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db), user: str = Depends(current_user)):
    if is_guest(user):
        wipe_owner(db, user)
    else:
        db.execute(delete(AuthToken).where(AuthToken.token_hash == hash_token(token_of(request))))
        db.commit()
    return {"ok": True}
