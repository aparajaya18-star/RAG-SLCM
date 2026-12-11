from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from app import config
from app.access import current_user, owned, quota_key
from app.generation.errors import http_error
from app.quota import charge, refund
from app.db import get_db
from app.models import Assessment, Attempt, Document, StudySession, Subject
from app.context import resolve_document_ids
from app.ingestion.pdf_loader import load_pdf
from app.storage.retriever import gather_chunks
from app.generation.practice import (
    generate_mcqs,
    generate_paper,
    default_sections,
    extract_blueprint,
    generate_flashcards,
    generate_revision_sheet,
    generate_concept_map
)
from app.generation.grading import score_mcq, score_cards, grade_paper
from app.serializers import assessment_to_dict, attempt_to_dict

router = APIRouter(prefix="/practice", tags=["practice"])

UPLOAD_DIR = config.DATA_DIR / "uploads"

Difficulty = Literal["easy", "medium", "hard"]

EXAM_LABELS = {
    "mid_semester": "Mid-semester paper",
    "end_semester": "End-semester paper",
    "custom": "Practice test"
}

class Scope(BaseModel):
    subject_id: str | None = None
    session_id: str | None = None
    document_ids: list[str] | None = None
    topic: str | None = None

class MCQRequest(Scope):
    count: int = Field(default=10, ge=1, le=30)
    difficulty: Difficulty = "medium"

class FlashcardRequest(Scope):
    count: int = Field(default=15, ge=5, le=40)
    difficulty: Difficulty = "medium"

class RevisionRequest(Scope):
    pass

class MapRequest(Scope):
    count: int = Field(default=14, ge=6, le=25)

class SectionSpec(BaseModel):
    title: str
    question_type: Literal["short_answer", "long_answer", "numerical"]
    count: int = Field(ge=1, le=20)
    marks_each: int = Field(ge=1, le=20)

class PaperRequest(Scope):
    exam_type: Literal["mid_semester", "end_semester", "custom"] = "custom"
    total_marks: int = Field(default=50, ge=20, le=200)
    duration_minutes: int = Field(default=90, ge=10, le=300)
    difficulty: Difficulty = "medium"
    sections: list[SectionSpec] | None = None
    pyq_document_ids: list[str] | None = None

class BlueprintRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1)

class AttemptCreate(BaseModel):
    answers: list[int | None] | None = None
    written: dict[str, str] | None = None
    known: list[int] | None = None

class AssessmentMove(BaseModel):
    subject_id: str | None

def read_pyq_text(db: Session, document_ids: list[str], limit: int, user: str):
    documents = list(db.scalars(
        select(Document).where(
            Document.id.in_(document_ids),
            Document.owner == user,
            Document.document_type == "pyq"
        )
    ))[:4]

    parts = []

    for document in documents:
        path = UPLOAD_DIR / f"{document.id}_{document.filename}"

        if not path.is_file():
            continue

        text = "\n".join(page["text"] for page in load_pdf(str(path)))
        parts.append(f"[Past paper: {document.filename}]\n{text[:limit]}")

    return "\n\n".join(parts)

def prepare_material(db: Session, body: Scope, limit: int, user: str):
    subject_id = body.subject_id

    if body.session_id is not None:
        session = owned(db, StudySession, body.session_id, user)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        subject_id = subject_id or session.subject_id

    if subject_id is not None and owned(db, Subject, subject_id, user) is None:
        raise HTTPException(status_code=404, detail="Subject not found.")

    document_ids = resolve_document_ids(
        db,
        subject_id,
        body.document_ids,
        exclude_pyq=True,
        owner=user
    )
    chunks = gather_chunks(body.topic, document_ids, limit)

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No study material found for this request. Upload or select documents first."
        )

    return subject_id, chunks

def save_assessment(db: Session, user, kind, title, subject_id, session_id, config, content):
    assessment = Assessment(
        owner=user,
        kind=kind,
        title=title,
        subject_id=subject_id,
        session_id=session_id,
        config=config,
        content=content
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment_to_dict(assessment)

@router.post("/mcq")
def create_mcqs(body: MCQRequest, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    subject_id, chunks = prepare_material(db, body, limit=20, user=user)

    charge(db, key)
    try:
        content = generate_mcqs(chunks, body.count, body.difficulty, body.topic)
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Quiz generation")

    config = {"count": body.count, "difficulty": body.difficulty, "topic": body.topic}
    title = f"MCQs: {body.topic}" if body.topic else "MCQ practice"
    return save_assessment(db, user, "mcq", title, subject_id, body.session_id, config, content)

@router.post("/flashcards")
def create_flashcards(body: FlashcardRequest, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    subject_id, chunks = prepare_material(db, body, limit=24, user=user)

    charge(db, key)
    try:
        content = generate_flashcards(chunks, body.count, body.difficulty, body.topic)
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Flashcard generation")

    config = {"count": body.count, "difficulty": body.difficulty, "topic": body.topic}
    title = f"Flashcards: {body.topic}" if body.topic else "Flashcards"
    return save_assessment(db, user, "flashcards", title, subject_id, body.session_id, config, content)

@router.post("/revision")
def create_revision_sheet(body: RevisionRequest, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    subject_id, chunks = prepare_material(db, body, limit=30, user=user)

    charge(db, key)
    try:
        content = generate_revision_sheet(chunks, body.topic)
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Revision sheet generation")

    config = {"topic": body.topic}
    title = content["title"] if not body.topic else f"Revision: {body.topic}"
    return save_assessment(db, user, "revision", title, subject_id, body.session_id, config, content)

@router.post("/map")
def create_concept_map(body: MapRequest, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    subject_id, chunks = prepare_material(db, body, limit=24, user=user)

    charge(db, key)
    try:
        content = generate_concept_map(chunks, body.count, body.topic)
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Concept map generation")

    config = {"count": body.count, "topic": body.topic}
    title = f"Map: {body.topic}" if body.topic else content["title"]
    return save_assessment(db, user, "map", title, subject_id, body.session_id, config, content)

@router.post("/blueprint")
def read_blueprint(body: BlueprintRequest, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    text = read_pyq_text(db, body.document_ids, limit=10000, user=user)

    if not text:
        raise HTTPException(
            status_code=400,
            detail="No readable past papers found. Mark documents as past papers first."
        )

    charge(db, key)
    try:
        return extract_blueprint(text)
    except ValueError as error:
        refund(db, key)
        raise HTTPException(status_code=422, detail=str(error))
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Reading the past papers")

@router.post("/paper")
def create_paper(body: PaperRequest, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    subject_id, chunks = prepare_material(db, body, limit=25, user=user)

    style = None

    if body.pyq_document_ids:
        style = read_pyq_text(db, body.pyq_document_ids, limit=6000, user=user)

        if not style:
            raise HTTPException(
                status_code=400,
                detail="The selected past papers could not be read."
            )

    sections = (
        [spec.model_dump() for spec in body.sections]
        if body.sections
        else default_sections(body.total_marks)
    )
    label = EXAM_LABELS[body.exam_type]

    charge(db, key)
    try:
        content = generate_paper(chunks, label, body.difficulty, sections, style)
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Paper generation")

    config = {
        "exam_type": body.exam_type,
        "total_marks": sum(s["count"] * s["marks_each"] for s in sections),
        "duration_minutes": body.duration_minutes,
        "difficulty": body.difficulty,
        "topic": body.topic,
        "sections": sections,
        "grounded_in_pyq": style is not None
    }
    return save_assessment(db, user, "paper", label, subject_id, body.session_id, config, content)

@router.get("")
def list_assessments(
    subject_id: str | None = None,
    session_id: str | None = None,
    kind: str | None = None,
    db: Session = Depends(get_db),
    user: str = Depends(current_user)
):
    query = (
        select(Assessment)
        .where(Assessment.owner == user)
        .order_by(Assessment.created_at.desc())
    )

    if subject_id is not None:
        query = query.where(Assessment.subject_id == subject_id)
    if session_id is not None:
        query = query.where(Assessment.session_id == session_id)
    if kind is not None:
        query = query.where(Assessment.kind == kind)

    counts = {}
    best = {}

    for assessment_id, score, total in db.execute(
        select(Attempt.assessment_id, Attempt.score, Attempt.total)
        .join(Assessment, Assessment.id == Attempt.assessment_id)
        .where(Assessment.owner == user)
    ):
        counts[assessment_id] = counts.get(assessment_id, 0) + 1
        percent = round(100 * score / total) if total else 0
        best[assessment_id] = max(best.get(assessment_id, 0), percent)

    return {"assessments": [
        {
            **assessment_to_dict(a, include_content=False),
            "attempt_count": counts.get(a.id, 0),
            "best_percent": best.get(a.id)
        }
        for a in db.scalars(query)
    ]}

@router.get("/{assessment_id}")
def get_assessment(assessment_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    assessment = owned(db, Assessment, assessment_id, user)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return assessment_to_dict(assessment)

@router.post("/{assessment_id}/attempts")
def submit_attempt(assessment_id: str, body: AttemptCreate, db: Session = Depends(get_db), user: str = Depends(current_user), key: str = Depends(quota_key)):
    assessment = owned(db, Assessment, assessment_id, user)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    if assessment.kind in ("revision", "map"):
        raise HTTPException(status_code=400, detail="This kind of practice set has no attempts.")

    graded_by_ai = assessment.kind == "paper"
    if graded_by_ai:
        charge(db, key)

    try:
        if assessment.kind == "mcq":
            result = score_mcq(assessment.content, body.answers or [])
        elif assessment.kind == "flashcards":
            result = score_cards(assessment.content, body.known or [])
        else:
            result = grade_paper(assessment.content, body.written or {})
    except ValueError as error:
        if graded_by_ai:
            refund(db, key)
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        if graded_by_ai:
            refund(db, key)
        raise http_error(error, "Marking")

    attempt = Attempt(
        assessment_id=assessment_id,
        score=result["score"],
        total=result["total"],
        data=result["data"]
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt_to_dict(attempt)

@router.get("/{assessment_id}/attempts")
def list_attempts(assessment_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    if owned(db, Assessment, assessment_id, user) is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    rows = db.scalars(
        select(Attempt)
        .where(Attempt.assessment_id == assessment_id)
        .order_by(Attempt.created_at.desc())
    )
    return {"attempts": [attempt_to_dict(a) for a in rows]}

@router.patch("/{assessment_id}")
def move_assessment(assessment_id: str, body: AssessmentMove, db: Session = Depends(get_db), user: str = Depends(current_user)):
    assessment = owned(db, Assessment, assessment_id, user)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    if body.subject_id is not None and owned(db, Subject, body.subject_id, user) is None:
        raise HTTPException(status_code=404, detail="Subject not found.")
    assessment.subject_id = body.subject_id
    db.commit()
    return assessment_to_dict(assessment, include_content=False)

@router.delete("/{assessment_id}")
def delete_assessment(assessment_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    assessment = owned(db, Assessment, assessment_id, user)
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    db.execute(delete(Attempt).where(Attempt.assessment_id == assessment_id))
    db.delete(assessment)
    db.commit()
    return {"message": "Assessment deleted.", "assessment_id": assessment_id}