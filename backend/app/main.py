import asyncio
from pathlib import Path
from uuid import UUID, uuid4
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app import config
from app.access import current_user, is_guest, owned, quota_key
from app.generation.errors import http_error
from app.guests import purge_guests
from app.quota import charge, refund, usage_info
from app.db import Base, SessionLocal, engine, get_db, migrate
from app.models import Document, Subject
from app.serializers import document_to_dict
from app.context import resolve_document_ids
from app.routers import auth, subjects, sessions, practice
# Import chroma_store before pdf_loader (pymupdf) so grpc/chromadb binds to
# the environment's newer libstdc++.so.6 before pymupdf loads the system copy.
from app.storage.chroma_store import (
    store_chunks,
    list_documents,
    delete_document
)
from app.ingestion.pdf_loader import PDFProcessingError, load_pdf
from app.ingestion.chunker import split_pages
from app.ingestion.plan import plan_lines
from app.generation.plan_topics import extract_topics
from app.embeddings.embedder import embed_texts
from app.embeddings.limits import budget, estimate_seconds, MAX_INDEX_SECONDS
from app.generation.answer_generator import answer_question, study, Mode, Level

def purge_expired():
    with SessionLocal() as db:
        purge_guests(db)

async def purge_loop():
    while True:
        await asyncio.sleep(1800)
        try:
            await asyncio.to_thread(purge_expired)
        except Exception:
            pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    migrate(engine, config.DEFAULT_OWNER)
    with SessionLocal() as db:
        known = set(db.scalars(select(Document.id)))
        for item in list_documents():
            if item["document_id"] not in known:
                db.add(Document(
                    id=item["document_id"],
                    filename=item["filename"],
                    pages=item["pages"],
                    chunks=item["chunks"],
                    owner=config.DEFAULT_OWNER
                ))
        db.commit()
        purge_guests(db)
    task = asyncio.create_task(purge_loop())
    yield
    task.cancel()

app = FastAPI(
    title="RAG-SLCM API",
    description="AI-powered study assistant",
    version="0.2.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(auth.router)
app.include_router(subjects.router)
app.include_router(sessions.router)
app.include_router(practice.router)

UPLOAD_DIR = config.DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
DOCUMENT_TYPES = {"material", "pyq"}

stages = {}


@app.get("/processing/{job}")
def processing(job: UUID):
    return {"stage": stages.get(job)}


@app.get("/documents/{document_id}/pdf")
def original(
    document_id: UUID,
    db: Session = Depends(get_db),
    user: str = Depends(current_user)
):
    if owned(db, Document, str(document_id), user) is None:
        raise HTTPException(404, "Original PDF unavailable.")
    for path in UPLOAD_DIR.glob(f"{document_id}_*"):
        if path.suffix.lower() == ".pdf" and path.is_file() and not path.is_symlink():
            return FileResponse(path, media_type="application/pdf")
    raise HTTPException(404, "Original PDF unavailable.")


class QuestionRequest(BaseModel):
    mode: Mode | None = None
    level: Level = "Intermediate"
    history: list[str] = []
    question: str
    subject_id: str | None = None
    document_ids: list[str] | None = None

class DocumentUpdate(BaseModel):
    subject_id: str | None = None
    document_type: str | None = None

@app.get("/")
def root():
    return {"message": "Welcome to RAG-SLCM API"}

@app.get("/me")
def me(user: str = Depends(current_user)):
    return {"user": user, "guest": is_guest(user)}

@app.get("/usage")
def usage(db: Session = Depends(get_db), key: str = Depends(quota_key)):
    return usage_info(db, key)

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("material"),
    job: UUID | None = None,
    db: Session = Depends(get_db),
    user: str = Depends(current_user)
):
    raw_filename = (file.filename or "").replace("\\", "/")
    safe_filename = Path(raw_filename).name
    if not safe_filename or Path(safe_filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    if document_type not in DOCUMENT_TYPES:
        raise HTTPException(status_code=400, detail="Invalid document type.")

    cap = config.GUEST_DOCS if is_guest(user) else config.MAX_DOCS
    if db.scalar(select(func.count()).select_from(Document).where(Document.owner == user)) >= cap:
        raise HTTPException(
            status_code=403,
            detail=(
                f"Guests can keep {cap} documents. Create an account for more."
                if is_guest(user)
                else f"You can keep up to {cap} documents. Delete one to add another."
            )
        )

    document_id = str(uuid4())
    file_path = UPLOAD_DIR / f"{document_id}_{safe_filename}"
    written = False

    try:
        file_content = file.file.read()

        if not file_content:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")

        if len(file_content) > 20 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="PDF exceeds the 20 MB limit.")

        file_path.write_bytes(file_content)
        written = True
        if job:
            stages[job] = "Extracting pages"
        pages = load_pdf(str(file_path))

        if not pages:
            raise HTTPException(
                status_code=422,
                detail="No extractable text found. The PDF may be scanned or empty."
            )

        chunks = split_pages(pages)
        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="No extractable text chunks found in the PDF."
            )

        texts = [chunk["text"] for chunk in chunks]
        seconds = estimate_seconds(texts)
        if seconds > MAX_INDEX_SECONDS:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"This PDF has about {len(texts)} passages, which would take around "
                    f"{round(seconds / 60)} minutes to index at the current free limits. "
                    "Split it into smaller PDFs, or upload only the chapters you need."
                )
            )

        budget.reserve(len(texts))
        embedded = [0]

        def report(done, total):
            embedded[0] = done
            if job:
                stages[job] = f"Indexing passages {done}/{total}"

        if job:
            stages[job] = f"Indexing passages 0/{len(texts)}"
        try:
            embeddings = embed_texts(texts, progress=report)
        except BaseException:
            budget.release(len(texts) - embedded[0])
            raise

        stored = store_chunks(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
            source_name=safe_filename
        )

        db.add(Document(
            owner=user,
            id=document_id,
            filename=safe_filename,
            pages=len(pages),
            chunks=stored,
            document_type=document_type
        ))
        db.commit()

        return {
            "message": "Document uploaded successfully.",
            "document_id": document_id,
            "filename": safe_filename,
            "pages": len(pages),
            "chunks": stored
        }
    except PDFProcessingError as error:
        if written:
            file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(error))
    except HTTPException:
        if written:
            file_path.unlink(missing_ok=True)
        raise
    except Exception as error:
        if written:
            file_path.unlink(missing_ok=True)
        raise http_error(error, "Document processing")

    finally:
        stages.pop(job, None)

@app.get("/documents")
def get_documents(db: Session = Depends(get_db), user: str = Depends(current_user)):
    """List all uploaded documents."""
    rows = db.scalars(select(Document).where(Document.owner == user).order_by(func.lower(Document.filename)))
    return {"documents": [document_to_dict(row) for row in rows]}

@app.get("/documents/{document_id}")
def get_document_details(document_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    """Get details of one uploaded document."""

    document = owned(db, Document, document_id, user)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return document_to_dict(document)

@app.patch("/documents/{document_id}")
def update_document(
    document_id: str,
    body: DocumentUpdate,
    db: Session = Depends(get_db),
    user: str = Depends(current_user)
):
    """Move a document between subjects or change its type."""

    document = owned(db, Document, document_id, user)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    changes = body.model_dump(exclude_unset=True)

    if "subject_id" in changes:
        subject_id = changes["subject_id"]
        if subject_id is not None and owned(db, Subject, subject_id, user) is None:
            raise HTTPException(status_code=404, detail="Subject not found.")
        document.subject_id = subject_id

    if changes.get("document_type") is not None:
        if changes["document_type"] not in DOCUMENT_TYPES:
            raise HTTPException(status_code=400, detail="Invalid document type.")
        document.document_type = changes["document_type"]

    db.commit()

    return document_to_dict(document)

@app.delete("/documents/{document_id}")
def remove_document(document_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    """Delete a document and its stored chunks."""

    document = owned(db, Document, document_id, user)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    deleted_chunks = delete_document(document_id)
    db.delete(document)
    db.commit()

    # Remove the original uploaded PDF as well.
    for stored_file in UPLOAD_DIR.iterdir():
        if (
            stored_file.is_file()
            and stored_file.name.startswith(f"{document_id}_")
        ):
            stored_file.unlink()

    return {
        "message": "Document deleted successfully.",
        "document_id": document_id,
        "deleted_chunks": deleted_chunks
    }

@app.get("/documents/{document_id}/file")
def get_document_file(document_id: str, db: Session = Depends(get_db), user: str = Depends(current_user)):
    """Serve the original PDF for in-app reading."""

    document = owned(db, Document, document_id, user)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = UPLOAD_DIR / f"{document_id}_{document.filename}"

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="The original file is no longer available."
        )

    return FileResponse(
        file_path,
        media_type="application/pdf",
        filename=document.filename,
        content_disposition_type="inline"
    )

@app.post("/chat/ask")
def ask_question(
    request: QuestionRequest,
    db: Session = Depends(get_db),
    user: str = Depends(current_user),
    key: str = Depends(quota_key)
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if request.subject_id is not None and owned(db, Subject, request.subject_id, user) is None:
        raise HTTPException(
            status_code=404,
            detail="Subject not found."
        )

    document_ids = resolve_document_ids(
        db,
        subject_id=request.subject_id,
        document_ids=request.document_ids,
        owner=user
    )

    charge(db, key)
    try:
        if request.mode:
            return study(question, document_ids, request.mode, request.level, request.history)
        result = answer_question(
            question,
            selected_document_ids=document_ids
        )
        return result
    except Exception as error:
        refund(db, key)
        raise http_error(error, "Answer generation")

@app.put("/course-plans/{key}")
def replace_plan(
    key: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: str = Depends(current_user)
):
    if owned(db, Subject, str(key), user) is None:
        raise HTTPException(404, "Subject not found.")
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Choose a PDF.")
    data = file.file.read(20 * 1024 * 1024 + 1)
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(413, "Course plans must be under 20 MB.")
    directory = UPLOAD_DIR / "plans"
    directory.mkdir(exist_ok=True)
    temp = directory / f"{uuid4()}.tmp"
    try:
        temp.write_bytes(data)
        if b"%PDF-" not in data[:1024]:
            raise HTTPException(422, "Invalid PDF.")
        pages = load_pdf(str(temp))
        texts = [page["text"] for page in pages]
        try:
            lines = extract_topics("\n".join(texts))
        except Exception:
            lines = []
        if not lines:
            lines = plan_lines(texts)
        temp.replace(directory / f"{key}.pdf")
        return {"lines": lines}
    except PDFProcessingError as exc:
        raise HTTPException(422, str(exc))
    finally:
        temp.unlink(missing_ok=True)


@app.get("/course-plans/{key}")
def read_plan(key: UUID, db: Session = Depends(get_db), user: str = Depends(current_user)):
    if owned(db, Subject, str(key), user) is None:
        raise HTTPException(404, "Subject not found.")
    path = UPLOAD_DIR / "plans" / f"{key}.pdf"
    if not path.is_file():
        raise HTTPException(404, "Plan unavailable.")
    return FileResponse(path, media_type="application/pdf", headers={"Cache-Control":"no-store"})


@app.delete("/course-plans/{key}")
def delete_plan(key: UUID, db: Session = Depends(get_db), user: str = Depends(current_user)):
    if owned(db, Subject, str(key), user) is None:
        raise HTTPException(404, "Subject not found.")
    (UPLOAD_DIR / "plans" / f"{key}.pdf").unlink(missing_ok=True)
    return {"deleted": True}
