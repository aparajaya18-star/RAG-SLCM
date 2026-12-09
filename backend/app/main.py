import os
from pathlib import Path
from uuid import UUID, uuid4
from fastapi.responses import FileResponse

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from app.auth import router, current_user, owned_ids, require_owner, claim
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import chroma_store before pdf_loader (pymupdf) so grpc/chromadb binds to
# the environment's newer libstdc++.so.6 before pymupdf loads the system copy.
from app.storage.chroma_store import (
    store_chunks,
    list_documents,
    get_document,
    delete_document
)
from app.ingestion.pdf_loader import PDFProcessingError, load_pdf
from app.ingestion.office import office_preview
from app.ingestion.chunker import split_pages
from app.embeddings.embedder import embed_texts
from app.generation.answer_generator import answer_question, study, Mode, Level

app = FastAPI(
    title="RAG-SLCM API",
    description="AI-powered study assistant",
    version="0.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

UPLOAD_DIR = Path(os.getenv("SLCM_DATA_DIR", Path(__file__).resolve().parents[1])) / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app.include_router(router)

@app.middleware("http")
async def protect_requests(request: Request, call_next):
    # A custom header forces cross-origin browsers through the CORS allowlist.
    if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("X-Requested-With") != "RAG-SLCM":
        return JSONResponse({"detail": "Missing request protection header."}, status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

stages = {}


@app.get("/processing/{job}")
def processing(job: UUID, user=Depends(current_user)):
    return {"stage": stages.get((user, job))}


@app.get("/documents/{document_id}/pdf")
def original(document_id: UUID, user=Depends(current_user)):
    require_owner(user, "document", document_id)
    for path in UPLOAD_DIR.glob(f"{document_id}_*"):
        if path.suffix.lower() == ".pdf" and path.is_file() and not path.is_symlink():
            return FileResponse(path, media_type="application/pdf")
    raise HTTPException(404, "Original PDF unavailable.")


class QuestionRequest(BaseModel):
    mode: Mode | None = None
    level: Level = "Intermediate"
    history: list[str] = []
    question: str
    document_ids: list[str] | None = None

@app.get("/")
def root():
    return {"message": "Welcome to RAG-SLCM API"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/documents/upload")
def upload_document(file: UploadFile = File(...), job: UUID | None = None, user=Depends(current_user)):
    raw_filename = (file.filename or "").replace("\\", "/")
    safe_filename = Path(raw_filename).name
    extension = Path(safe_filename).suffix.lower()
    if extension not in {".pdf", ".docx", ".pptx"}:
        raise HTTPException(
            status_code=400,
            detail="Choose a PDF, DOCX or PPTX file."
        )

    document_id = str(uuid4())
    file_path = UPLOAD_DIR / f"{document_id}_{safe_filename}"
    preview_path = UPLOAD_DIR / f"{document_id}_preview.pdf" if extension != ".pdf" else file_path
    written = False

    try:
        file_content = file.file.read(20 * 1024 * 1024 + 1)

        if not file_content:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")

        if len(file_content) > 20 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Source exceeds the 20 MB limit.")

        file_path.write_bytes(file_content)
        written = True
        if job:
            stages[(user, job)] = "Extracting pages"
        if extension != ".pdf":
            preview_path.write_bytes(office_preview(file_content, extension))
        pages = load_pdf(str(preview_path))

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
        if job:
            stages[(user, job)] = "Indexing passages"
        embeddings = embed_texts(texts)

        stored = store_chunks(
            chunks=chunks,
            embeddings=embeddings,
            document_id=document_id,
            source_name=safe_filename
        )

        claim(user, "document", document_id)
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
            preview_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(error))
    except HTTPException:
        if written:
            file_path.unlink(missing_ok=True)
            preview_path.unlink(missing_ok=True)
        raise
    except Exception as error:
        if written:
            file_path.unlink(missing_ok=True)
            preview_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )

    finally:
        stages.pop((user, job), None)

@app.get("/documents")
def get_documents(user=Depends(current_user)):
    """List all uploaded documents."""
    allowed = set(owned_ids(user))
    return {"documents": [d for d in list_documents() if d["document_id"] in allowed]}


@app.get("/documents/{document_id}")
def get_document_details(document_id: UUID, user=Depends(current_user)):
    require_owner(user, "document", document_id)
    document_id = str(document_id)
    """Get details of one uploaded document."""

    document = get_document(document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return document

@app.delete("/documents/{document_id}")
def remove_document(document_id: UUID, user=Depends(current_user)):
    require_owner(user, "document", document_id)
    document_id = str(document_id)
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
def ask_question(request: QuestionRequest, user=Depends(current_user)):
    allowed = set(owned_ids(user))
    if request.document_ids is None:
        request.document_ids = sorted(allowed)
    elif any(doc not in allowed for doc in request.document_ids):
        raise HTTPException(404, "Content not found.")
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        if request.mode:
            return study(question, request.document_ids, request.mode, request.level, request.history)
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

@app.put("/course-plans/{key}")
def replace_plan(key: UUID, file: UploadFile = File(...), user=Depends(current_user)):
    claim(user, "plan", key)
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
        lines = list(dict.fromkeys(line.strip() for page in pages
                                   for line in page["text"].splitlines() if line.strip()))
        temp.replace(directory / f"{key}.pdf")
        return {"lines": lines}
    except PDFProcessingError as exc:
        raise HTTPException(422, str(exc))
    finally:
        temp.unlink(missing_ok=True)


@app.get("/course-plans/{key}")
def read_plan(key: UUID, user=Depends(current_user)):
    require_owner(user, "plan", key)
    path = UPLOAD_DIR / "plans" / f"{key}.pdf"
    if not path.is_file():
        raise HTTPException(404, "Plan unavailable.")
    return FileResponse(path, media_type="application/pdf", headers={"Cache-Control":"no-store"})


@app.delete("/course-plans/{key}")
def delete_plan(key: UUID, user=Depends(current_user)):
    require_owner(user, "plan", key)
    (UPLOAD_DIR / "plans" / f"{key}.pdf").unlink(missing_ok=True)
    return {"deleted": True}
