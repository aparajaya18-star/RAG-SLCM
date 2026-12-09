import os
from pathlib import Path
import chromadb

# Persistent storage location
DB_PATH = Path(os.getenv("SLCM_DATA_DIR", Path(__file__).resolve().parents[2])) / "chroma_db"

client = chromadb.PersistentClient(path=str(DB_PATH))

collection = client.get_or_create_collection(
    name="course_materials",
    metadata={"hnsw:space": "cosine"}
)

CHROMA_BATCH_SIZE = 500


def store_chunks(
    chunks: list,
    embeddings: list,
    document_id: str,
    source_name: str
):
    """Store text chunks, embeddings, and metadata."""

    if len(chunks) != len(embeddings):
        raise ValueError("Number of chunks and embeddings must match.")

    if not chunks:
        return 0

    ids = []
    documents = []
    metadatas = []

    for chunk, embedding in zip(chunks, embeddings):
        page = chunk["metadata"]["page"]
        chunk_number = chunk["metadata"]["chunk"]

        ids.append(f"{document_id}_p{page}_c{chunk_number}")
        documents.append(chunk["text"])

        metadatas.append({
            "document_id": document_id,
            "source": source_name,
            "page": page,
            "chunk": chunk_number
        })

    for start in range(0, len(ids), CHROMA_BATCH_SIZE):
        end = start + CHROMA_BATCH_SIZE
        collection.upsert(
            ids=ids[start:end],
            documents=documents[start:end],
            embeddings=embeddings[start:end],
            metadatas=metadatas[start:end]
        )

    return len(ids)

def list_documents():
    """Return a summary of every document in the collection."""

    records = collection.get(include=["metadatas"])
    documents = {}

    for metadata in records["metadatas"]:
        document_id = metadata["document_id"]

        if document_id not in documents:
            documents[document_id] = {
                "document_id": document_id,
                "filename": metadata["source"],
                "pages": set(),
                "chunks": 0
            }

        documents[document_id]["pages"].add(metadata["page"])
        documents[document_id]["chunks"] += 1

    result = []

    for document in documents.values():
        document["pages"] = len(document["pages"])
        result.append(document)

    return sorted(result, key=lambda item: item["filename"].lower())

def get_document(document_id: str):
    """Return details for one document, or None if it doesn't exist."""

    records = collection.get(
        where={"document_id": document_id},
        include=["metadatas"]
    )

    if not records["ids"]:
        return None

    metadatas = records["metadatas"]

    return {
        "document_id": document_id,
        "filename": metadatas[0]["source"],
        "pages": len({metadata["page"] for metadata in metadatas}),
        "chunks": len(records["ids"])
    }

def delete_document(document_id: str):
    """Delete all stored chunks belonging to a document."""

    document = get_document(document_id)

    if document is None:
        return 0

    collection.delete(
        where={"document_id": document_id}
    )

    return document["chunks"]