from app.storage.chroma_store import store_chunks, collection
from app.ingestion.pdf_loader import load_pdf
from app.ingestion.chunker import split_pages
from app.embeddings.embedder import embed_texts

PDF_PATH = "sample.pdf"

# 1. Extract PDF text
pages = load_pdf(PDF_PATH)

# 2. Generate chunks
chunks = split_pages(pages)

# 3. Generate embeddings
texts = [chunk["text"] for chunk in chunks]
embeddings = embed_texts(texts)

# 4. Store everything in ChromaDB
stored = store_chunks(
    chunks=chunks,
    embeddings=embeddings,
    document_id="sample_pdf_test",
    source_name="sample.pdf"
)

print("Chunks generated:", len(chunks))
print("Embeddings generated:", len(embeddings))
print("Chunks stored:", stored)
print("Total records in collection:", collection.count())