from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

def new_id() -> str:
    return str(uuid4())

def now() -> datetime:
    return datetime.now(timezone.utc)

class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    owner: Mapped[str]
    name: Mapped[str]
    code: Mapped[str | None]
    description: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(default=now)

class StudySession(Base):
    __tablename__ = "study_sessions"

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    owner: Mapped[str]
    subject_id: Mapped[str | None] = mapped_column(ForeignKey("subjects.id"), index=True)
    title: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now)

class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(primary_key=True)
    owner: Mapped[str]
    filename: Mapped[str]
    pages: Mapped[int]
    chunks: Mapped[int]
    subject_id: Mapped[str | None] = mapped_column(ForeignKey("subjects.id"), index=True)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("study_sessions.id"), index=True)
    document_type: Mapped[str] = mapped_column(default="material")
    created_at: Mapped[datetime] = mapped_column(default=now)

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("study_sessions.id"), index=True)
    role: Mapped[str]
    content: Mapped[str]
    sources: Mapped[list | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)

class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    owner: Mapped[str]
    kind: Mapped[str]
    title: Mapped[str]
    subject_id: Mapped[str | None] = mapped_column(ForeignKey("subjects.id"), index=True)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("study_sessions.id"), index=True)
    config: Mapped[dict] = mapped_column(JSON)
    content: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)

class Attempt(Base):
    __tablename__ = "attempts"

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    assessment_id: Mapped[str] = mapped_column(ForeignKey("assessments.id"), index=True)
    score: Mapped[float]
    total: Mapped[float]
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)


class PlanItem(Base):
    __tablename__ = "plan_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey("subjects.id"), index=True)
    text: Mapped[str]
    done: Mapped[bool] = mapped_column(default=False)
    position: Mapped[int]


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now)


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(index=True)
    guest: Mapped[bool] = mapped_column(default=False)
    expires_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(default=now)


class Usage(Base):
    __tablename__ = "usage"

    key: Mapped[str] = mapped_column(primary_key=True)
    day: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int] = mapped_column(default=0)
