from fastapi import HTTPException, Request

def current_user(request: Request) -> str:
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Access key required.")
    return user

def owned(db, model, item_id, user: str):
    item = db.get(model, item_id)
    return item if item is not None and item.owner == user else None
