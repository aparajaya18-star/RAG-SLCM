from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Subject, Document, StudySession
from app.serializers import subject_to_dict, document_to_dict

router = APIRouter(prefix="/subjects", tags=["subjects"])

class SubjectCreate(BaseModel):
    name: str
    code: str | None = None
    description: str | None = None

class SubjectUpdate(BaseModel):
    name: str | None = None
    code: str | None = None
    description: str | None = None

def get_subject_or_404(db: Session, subject_id: str) -> Subject:
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    return subject

@router.post("")
def create_subject(body: SubjectCreate, db: Session = Depends(get_db)):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Subject name cannot be empty.")
    subject = Subject(name=name, code=body.code, description=body.description)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject_to_dict(subject)

@router.get("")
def list_subjects(db: Session = Depends(get_db)):
    counts = dict(db.execute(
        select(Document.subject_id, func.count())
        .where(Document.subject_id.is_not(None))
        .group_by(Document.subject_id)
    ).all())
    subjects = db.scalars(select(Subject).order_by(func.lower(Subject.name)))
    return {"subjects": [subject_to_dict(s, counts.get(s.id, 0)) for s in subjects]}

@router.get("/{subject_id}")
def get_subject(subject_id: str, db: Session = Depends(get_db)):
    subject = get_subject_or_404(db, subject_id)
    documents = list(db.scalars(
        select(Document)
        .where(Document.subject_id == subject_id)
        .order_by(func.lower(Document.filename))
    ))
    return {
        **subject_to_dict(subject, len(documents)),
        "documents": [document_to_dict(d) for d in documents]
    }

@router.patch("/{subject_id}")
def update_subject(subject_id: str, body: SubjectUpdate, db: Session = Depends(get_db)):
    subject = get_subject_or_404(db, subject_id)
    data = body.model_dump(exclude_unset=True)

    if "name" in data:
        data["name"] = (data["name"] or "").strip()
        if not data["name"]:
            raise HTTPException(status_code=400, detail="Subject name cannot be empty.")

    for field, value in data.items():
        setattr(subject, field, value)

    db.commit()
    return subject_to_dict(subject)

@router.delete("/{subject_id}")
def delete_subject(subject_id: str, db: Session = Depends(get_db)):
    subject = get_subject_or_404(db, subject_id)
    db.execute(update(Document).where(Document.subject_id == subject_id).values(subject_id=None))
    db.execute(update(StudySession).where(StudySession.subject_id == subject_id).values(subject_id=None))
    db.delete(subject)
    db.commit()
    return {
        "message": "Subject deleted. Its documents are back in the library.",
        "subject_id": subject_id
    }