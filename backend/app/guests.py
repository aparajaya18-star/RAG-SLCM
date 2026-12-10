from datetime import timedelta

from sqlalchemy import delete, select

from app import config
from app.access import utcnow
from app.models import (
    Assessment, Attempt, AuthToken, ChatMessage, Document, PlanItem,
    StudySession, Subject, Usage
)
from app.storage.chroma_store import delete_document

UPLOAD_DIR = config.DATA_DIR / "uploads"

def wipe_owner(db, owner: str):
    sessions = select(StudySession.id).where(StudySession.owner == owner)
    subjects = select(Subject.id).where(Subject.owner == owner)
    assessments = select(Assessment.id).where(Assessment.owner == owner)
    document_ids = list(db.scalars(select(Document.id).where(Document.owner == owner)))
    subject_ids = list(db.scalars(subjects))

    db.execute(delete(Attempt).where(Attempt.assessment_id.in_(assessments)))
    db.execute(delete(Assessment).where(Assessment.owner == owner))
    db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(sessions)))
    db.execute(delete(PlanItem).where(PlanItem.subject_id.in_(subjects)))
    db.execute(delete(Document).where(Document.owner == owner))
    db.execute(delete(StudySession).where(StudySession.owner == owner))
    db.execute(delete(Subject).where(Subject.owner == owner))
    db.execute(delete(AuthToken).where(AuthToken.owner == owner))
    db.commit()

    for document_id in document_ids:
        try:
            delete_document(document_id)
        except Exception:
            pass
        for path in UPLOAD_DIR.glob(f"{document_id}_*"):
            path.unlink(missing_ok=True)
    for subject_id in subject_ids:
        (UPLOAD_DIR / "plans" / f"{subject_id}.pdf").unlink(missing_ok=True)

def purge_guests(db) -> int:
    db.execute(delete(AuthToken).where(AuthToken.expires_at < utcnow()))
    db.commit()

    active = set(db.scalars(select(AuthToken.owner).where(AuthToken.guest.is_(True))))
    found = set()
    for model in (Subject, StudySession, Document, Assessment):
        found |= set(db.scalars(select(model.owner).where(model.owner.like("guest-%")).distinct()))

    stale = found - active
    for owner in stale:
        wipe_owner(db, owner)

    cutoff = (utcnow() - timedelta(days=7)).date().isoformat()
    db.execute(delete(Usage).where(Usage.day < cutoff))
    db.commit()
    return len(stale)
