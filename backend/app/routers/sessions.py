from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import Session

from app.access import current_user, owned, quota_key
from app.quota import charge, refund
from app.db import get_db
from app.models import StudySession, ChatMessage, Document, Subject, Assessment
from app.context import resolve_document_ids
from app.generation.answer_generator import Level, answer_question, study, study_markdown
from app.serializers import session_to_dict, message_to_dict

router = APIRouter(prefix="/sessions", tags=["sessions"])

DEFAULT_TITLE = "New chat"

ChatMode = Literal["Tutor", "Socratic"]

class SessionCreate(BaseModel):
    subject_id: str | None = None
    title: str | None = None

class SessionUpdate(BaseModel):
    title: str | None = None
    subject_id: str | None = None

class SessionQuestion(BaseModel):
    question: str
    document_ids: list[str] | None = None
    mode: ChatMode | None = None
    level: Level = "Intermediate"

def get_session_or_404(db: Session, session_id: str, user: str) -> StudySession:
    session = owned(db, StudySession, session_id, user)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session

def check_subject(db: Session, subject_id: str | None, user: str):
    if subject_id is not None and owned(db, Subject, subject_id, user) is None:
        raise HTTPException(status_code=404, detail="Subject not found.")

@router.post("")
def create_session(body: SessionCreate, db: Session = Depends(get_db), user: str = Depends(current_user)):
    check_subject(db, body.subject_id, user)
    session = StudySession(
        owner=user,
        subject_id=body.subject_id,
        title=(body.title or "").strip() or DEFAULT_TITLE
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session_to_dict(session)

@router.get("")
def list_sessions(subject_id: str | None = None, db: Session = Depends(get_db), user: str = Depends(current_user)):
    activity = (
        select(
            ChatMessage.session_id,
            func.max(ChatMessage.created_at).label("last_message"),
            func.count().label("message_count")
        )
        .group_by(ChatMessage.session_id)
        .subquery()
    )
    query = (
        select(StudySession, activity.c.last_message, activity.c.message_count)
        .outerjoin(activity, activity.c.session_id == StudySession.id)
    )
    query = query.where(StudySession.owner == user)
    if subject_id is not None:
        query = query.where(StudySession.subject_id == subject_id)

    rows = sorted(
        db.execute(query).all(),
        key=lambda row: row[1] or row[0].created_at,
        reverse=True
    )
    return {"sessions": [
        {
            **session_to_dict(session),
            "message_count": count or 0,
            "last_active": (last or session.created_at).isoformat()
        }
        for session, last, count in rows
    ]}

@router.get("/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    session = get_session_or_404(db, session_id, user)
    messages = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id)
    )
    return {
        **session_to_dict(session),
        "messages": [message_to_dict(m) for m in messages]
    }

@router.patch("/{session_id}")
def update_session(session_id: str, body: SessionUpdate, db: Session = Depends(get_db), user: str = Depends(current_user)):
    session = get_session_or_404(db, session_id, user)
    data = body.model_dump(exclude_unset=True)

    if "title" in data:
        title = (data["title"] or "").strip()
        if not title:
            raise HTTPException(status_code=400, detail="Title cannot be empty.")
        session.title = title

    if "subject_id" in data:
        check_subject(db, data["subject_id"], user)
        session.subject_id = data["subject_id"]

    db.commit()
    return session_to_dict(session)

@router.delete("/{session_id}")
def delete_session(session_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    session = get_session_or_404(db, session_id, user)
    db.execute(delete(ChatMessage).where(ChatMessage.session_id == session_id))
    db.execute(update(Document).where(Document.session_id == session_id).values(session_id=None))
    db.execute(update(Assessment).where(Assessment.session_id == session_id).values(session_id=None))
    db.delete(session)
    db.commit()
    return {"message": "Session deleted.", "session_id": session_id}

@router.post("/{session_id}/ask")
def ask_in_session(
    session_id: str,
    body: SessionQuestion,
    db: Session = Depends(get_db),
    user: str = Depends(current_user),
    key: str = Depends(quota_key)
):
    session = get_session_or_404(db, session_id, user)
    question = body.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    document_ids = resolve_document_ids(
        db,
        subject_id=session.subject_id,
        document_ids=body.document_ids,
        owner=user
    )

    previous = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.desc())
        .limit(6)
    )
    history = [{"role": m.role, "content": m.content} for m in reversed(list(previous))]

    charge(db, key)
    try:
        if body.mode:
            studied = study(
                question,
                document_ids,
                body.mode,
                body.level,
                [message["content"][:600] for message in history[-4:]]
            )
            result = {
                "answer": study_markdown(studied, body.mode),
                "sources": studied["sources"]
            }
        else:
            result = answer_question(
                question,
                selected_document_ids=document_ids,
                history=history
            )
    except Exception as error:
        refund(db, key)
        raise HTTPException(
            status_code=500,
            detail=f"Answer generation failed: {str(error)}"
        )

    db.add(ChatMessage(session_id=session_id, role="user", content=question))
    db.add(ChatMessage(
        session_id=session_id,
        role="assistant",
        content=result["answer"],
        sources=result["sources"]
    ))

    if session.title == DEFAULT_TITLE:
        session.title = question[:60].strip()

    db.commit()
    return result