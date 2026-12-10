from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert

from app import config
from app.access import utcnow
from app.models import Usage

def today() -> str:
    return utcnow().date().isoformat()

def limit_for(key: str) -> int:
    return config.GUEST_LIMIT if key.startswith("ip:") else config.DAILY_LIMIT

def resets_at() -> str:
    tomorrow = utcnow().date() + timedelta(days=1)
    return f"{tomorrow.isoformat()}T00:00:00Z"

def charge(db, key: str):
    limit, day = limit_for(key), today()
    db.execute(insert(Usage).values(key=key, day=day, count=0).on_conflict_do_nothing())
    changed = db.execute(
        update(Usage)
        .where(Usage.key == key, Usage.day == day, Usage.count < limit)
        .values(count=Usage.count + 1)
        .execution_options(synchronize_session=False)
    ).rowcount
    db.commit()

    if not changed:
        if key.startswith("ip:"):
            detail = f"Guests get {limit} AI messages a day. Create a free account for {config.DAILY_LIMIT}."
        else:
            detail = f"You have used all {limit} AI messages for today. The count resets at midnight UTC."
        raise HTTPException(status_code=429, detail=detail)

def refund(db, key: str):
    db.execute(
        update(Usage)
        .where(Usage.key == key, Usage.day == today(), Usage.count > 0)
        .values(count=Usage.count - 1)
        .execution_options(synchronize_session=False)
    )
    db.commit()

def usage_info(db, key: str) -> dict:
    guest = key.startswith("ip:")
    limit = limit_for(key)
    used = db.scalar(select(Usage.count).where(Usage.key == key, Usage.day == today())) or 0
    warn_at = max(limit - 2, 1) if guest else config.WARN_AT
    return {
        "used": used,
        "limit": limit,
        "remaining": max(limit - used, 0),
        "warn": used >= warn_at,
        "guest": guest,
        "guest_hours": config.GUEST_HOURS,
        "resets_at": resets_at(),
    }
