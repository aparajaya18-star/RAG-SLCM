from pathlib import Path
from uuid import uuid4
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, engine, get_db, migrate
from app.models import Document, Subject
from app.serializers import document_to_dict
from app.context import resolve_document_ids
from app.routers import subjects, sessions, practice
from app.ingestion.pdf_loader import load_pdf
from app.ingestion.chunker import split_pages
from app.embeddings.embedder import embed_texts
from app.storage.chroma_store import (
    store_chunks,
    list_documents,
    delete_document
)
from app.generation.answer_generator import answer_question

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    migrate(engine)
    with SessionLocal() as db:
        known = set(db.scalars(select(Document.id)))
        for item in list_documents():
            if item["document_id"] not in known:
                db.add(Document(
                    id=item["document_id"],
                    filename=item["filename"],
                    pages=item["pages"],
                    chunks=item["chunks"]
                ))
        db.commit()
    yield

app = FastAPI(
    title="RAG-SLCM API",
    description="AI-powered study assistant",
    version="0.2.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(subjects.router)
app.include_router(sessions.router)
app.include_router(practice.router)

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
DOCUMENT_TYPES = {"material", "pyq"}

class QuestionRequest(BaseModel):
    question: str
    subject_id: str | None = None
    document_ids: list[str] | None = None

class DocumentUpdate(BaseModel):
    subject_id: str | None = None
    document_type: str | None = None

@app.get("/")
def root():
    return {"message": "Welcome to RAG-SLCM API"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("material"),
    db: Session = Depends(get_db)
):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    if document_type not in DOCUMENT_TYPES:
        raise HTTPException(status_code=400, detail="Invalid document type.")

    document_id = str(uuid4())
    safe_filename = Path(file.filename).name
    file_path = UPLOAD_DIR / f"{document_id}_{safe_filename}"

    try:
        file_content = file.file.read()

        if not file_content:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")

        if len(file_content) > 20 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="PDF exceeds the 20 MB limit.")

        file_path.write_bytes(file_content)
        pages = load_pdf(str(file_path))

        if not pages:
            raise HTTPException(
                status_code=422,
                detail="No extractable text found. The PDF may be scanned or empty."
            )

        chunks = split_pages(pages)
        texts = [chunk["text"] for chunk in chunks]
        embeddings = embed_texts(texts)

        stored = store_chunks(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
            source_name=safe_filename
        )

        db.add(Document(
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
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )

@app.get("/documents")
def get_documents(db: Session = Depends(get_db)):
    """List all uploaded documents."""
    rows = db.scalars(select(Document).order_by(func.lower(Document.filename)))
    return {"documents": [document_to_dict(row) for row in rows]}

@app.get("/documents/{document_id}")
def get_document_details(document_id: str, db: Session = Depends(get_db)):
    """Get details of one uploaded document."""

    document = db.get(Document, document_id)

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
    db: Session = Depends(get_db)
):
    """Move a document between subjects or change its type."""

    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    changes = body.model_dump(exclude_unset=True)

    if "subject_id" in changes:
        subject_id = changes["subject_id"]
        if subject_id is not None and db.get(Subject, subject_id) is None:
            raise HTTPException(status_code=404, detail="Subject not found.")
        document.subject_id = subject_id

    if changes.get("document_type") is not None:
        if changes["document_type"] not in DOCUMENT_TYPES:
            raise HTTPException(status_code=400, detail="Invalid document type.")
        document.document_type = changes["document_type"]

    db.commit()

    return document_to_dict(document)

@app.delete("/documents/{document_id}")
def remove_document(document_id: str, db: Session = Depends(get_db)):
    """Delete a document and its stored chunks."""

    document = db.get(Document, document_id)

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
def get_document_file(document_id: str, db: Session = Depends(get_db)):
    """Serve the original PDF for in-app reading."""

    document = db.get(Document, document_id)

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
def ask_question(request: QuestionRequest, db: Session = Depends(get_db)):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if request.subject_id is not None and db.get(Subject, request.subject_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Subject not found."
        )

    document_ids = resolve_document_ids(
        db,
        subject_id=request.subject_id,
        document_ids=request.document_ids
    )

    try:
        result = answer_question(
            question,
            selected_document_ids=document_ids
        )
        return result
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Answer generation failed: {str(error)}"
        )