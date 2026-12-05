from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.ingestion.pdf_loader import load_pdf
from app.ingestion.chunker import split_pages
from app.embeddings.embedder import embed_texts
from app.storage.chroma_store import (
    store_chunks,
    list_documents,
    get_document,
    delete_document
)
from app.generation.answer_generator import answer_question

app = FastAPI(
    title="RAG-SLCM API",
    description="AI-powered study assistant",
    version="0.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

class QuestionRequest(BaseModel):
    question: str
    document_ids: list[str] | None = None

@app.get("/")
def root():
    return {"message": "Welcome to RAG-SLCM API"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/documents/upload")
def upload_document(file: UploadFile = File(...)):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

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
def get_documents():
    """List all uploaded documents."""
    return {"documents": list_documents()}


@app.get("/documents/{document_id}")
def get_document_details(document_id: str):
    """Get details of one uploaded document."""

    document = get_document(document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return document

@app.delete("/documents/{document_id}")
def remove_document(document_id: str):
    """Delete a document and its stored chunks."""

    deleted_chunks = delete_document(document_id)

    if deleted_chunks == 0:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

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

@app.post("/chat/ask")
def ask_question(request: QuestionRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        result = answer_question(
            question,
            selected_document_ids=request.document_ids
        )
        return result
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Answer generation failed: {str(error)}"
        )