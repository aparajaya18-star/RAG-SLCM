
from app.ingestion.pdf_loader import load_pdf
from app.ingestion.chunker import split_pages
from app.embeddings.embedder import embed_texts

PDF_PATH = "sample.pdf"

# Extract and split the PDF
pages = load_pdf(PDF_PATH)
chunks = split_pages(pages)

# Start with only 3 chunks
sample_chunks = chunks[:3]

texts = [chunk["text"] for chunk in sample_chunks]

# Generate embeddings
embeddings = embed_texts(texts)

print("Chunks:", len(texts))
print("Embeddings:", len(embeddings))

for i, embedding in enumerate(embeddings):
    print(f"\nChunk {i}:")
    print("Vector dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])
