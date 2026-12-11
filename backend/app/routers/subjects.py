from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import Session

from app import config
from app.access import current_user, owned
from app.db import get_db
from app.models import Subject, Document, StudySession, PlanItem
from app.serializers import subject_to_dict, document_to_dict

router = APIRouter(prefix="/subjects", tags=["subjects"])

PLAN_DIR = config.DATA_DIR / "uploads" / "plans"
MAX_PLAN_ITEMS = 200

class PlanLines(BaseModel):
    lines: list[str]

class PlanItemUpdate(BaseModel):
    done: bool

class SubjectCreate(BaseModel):
    name: str
    code: str | None = None
    description: str | None = None

class SubjectUpdate(BaseModel):
    name: str | None = None
    code: str | None = None
    description: str | None = None

def get_subject_or_404(db: Session, subject_id: str, user: str) -> Subject:
    subject = owned(db, Subject, subject_id, user)
    if subject is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    return subject

@router.post("")
def create_subject(body: SubjectCreate, db: Session = Depends(get_db), user: str = Depends(current_user)):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Subject name cannot be empty.")
    subject = Subject(owner=user, name=name, code=body.code, description=body.description)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject_to_dict(subject)

@router.get("")
def list_subjects(db: Session = Depends(get_db), user: str = Depends(current_user)):
    counts = dict(db.execute(
        select(Document.subject_id, func.count())
        .where(Document.subject_id.is_not(None), Document.owner == user)
        .group_by(Document.subject_id)
    ).all())
    subjects = db.scalars(select(Subject).where(Subject.owner == user).order_by(func.lower(Subject.name)))
    return {"subjects": [subject_to_dict(s, counts.get(s.id, 0)) for s in subjects]}

@router.get("/{subject_id}")
def get_subject(subject_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    subject = get_subject_or_404(db, subject_id, user)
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
def update_subject(subject_id: str, body: SubjectUpdate, db: Session = Depends(get_db), user: str = Depends(current_user)):
    subject = get_subject_or_404(db, subject_id, user)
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
def delete_subject(subject_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    subject = get_subject_or_404(db, subject_id, user)
    db.execute(update(Document).where(Document.subject_id == subject_id).values(subject_id=None))
    db.execute(update(StudySession).where(StudySession.subject_id == subject_id).values(subject_id=None))
    db.execute(delete(PlanItem).where(PlanItem.subject_id == subject_id))
    (PLAN_DIR / f"{subject_id}.pdf").unlink(missing_ok=True)
    db.delete(subject)
    db.commit()
    return {
        "message": "Subject deleted. Its documents are back in the library.",
        "subject_id": subject_id
    }


def plan_to_dict(db: Session, subject_id: str):
    items = db.scalars(
        select(PlanItem).where(PlanItem.subject_id == subject_id).order_by(PlanItem.position)
    )
    return {
        "items": [{"item_id": i.id, "text": i.text, "done": i.done} for i in items],
        "has_pdf": (PLAN_DIR / f"{subject_id}.pdf").is_file()
    }

@router.get("/{subject_id}/plan")
def get_plan(subject_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    get_subject_or_404(db, subject_id, user)
    return plan_to_dict(db, subject_id)

@router.put("/{subject_id}/plan")
def save_plan(subject_id: str, body: PlanLines, db: Session = Depends(get_db), user: str = Depends(current_user)):
    get_subject_or_404(db, subject_id, user)
    lines = list(dict.fromkeys(
        line.strip()[:200] for line in body.lines if len(line.strip()) > 2
    ))[:MAX_PLAN_ITEMS]

    db.execute(delete(PlanItem).where(PlanItem.subject_id == subject_id))
    db.add_all(
        PlanItem(subject_id=subject_id, text=line, position=index)
        for index, line in enumerate(lines)
    )
    db.commit()
    return plan_to_dict(db, subject_id)

@router.patch("/{subject_id}/plan/{item_id}")
def update_plan_item(
    subject_id: str,
    item_id: int,
    body: PlanItemUpdate,
    db: Session = Depends(get_db),
    user: str = Depends(current_user)
):
    get_subject_or_404(db, subject_id, user)
    item = db.get(PlanItem, item_id)
    if item is None or item.subject_id != subject_id:
        raise HTTPException(status_code=404, detail="Plan item not found.")
    item.done = body.done
    db.commit()
    return {"item_id": item.id, "done": item.done}

@router.delete("/{subject_id}/plan/{item_id}")
def delete_plan_item(subject_id: str, item_id: int, db: Session = Depends(get_db), user: str = Depends(current_user)):
    get_subject_or_404(db, subject_id, user)
    item = db.get(PlanItem, item_id)
    if item is None or item.subject_id != subject_id:
        raise HTTPException(status_code=404, detail="Plan item not found.")
    db.delete(item)
    db.commit()
    return plan_to_dict(db, subject_id)

@router.delete("/{subject_id}/plan")
def delete_plan(subject_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    get_subject_or_404(db, subject_id, user)
    db.execute(delete(PlanItem).where(PlanItem.subject_id == subject_id))
    (PLAN_DIR / f"{subject_id}.pdf").unlink(missing_ok=True)
    db.commit()
    return plan_to_dict(db, subject_id)