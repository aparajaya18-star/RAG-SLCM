from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document

def resolve_document_ids(
    db: Session,
    subject_id: str | None = None,
    document_ids: list[str] | None = None,
    exclude_pyq: bool = False,
    *,
    owner: str
) -> list[str]:
    query = select(Document.id).where(Document.owner == owner)

    if subject_id is not None:
        query = query.where(Document.subject_id == subject_id)

    if document_ids is not None:
        query = query.where(Document.id.in_(document_ids))
    elif subject_id is None:
        query = query.where(Document.subject_id.is_(None))

    if exclude_pyq:
        query = query.where(Document.document_type != "pyq")

    return list(db.scalars(query))