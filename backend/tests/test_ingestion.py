from app.ingestion.pdf_loader import load_pdf
from app.ingestion.chunker import split_pages

PDF_PATH = "sample.pdf"

pages = load_pdf(PDF_PATH)
chunks = split_pages(pages)

print(f"Pages extracted: {len(pages)}")
print(f"Chunks generated: {len(chunks)}")

for chunk in chunks[:3]:
    print("\n--------------------")
    print("Metadata:", chunk["metadata"])
    print("Text:", chunk["text"][:200])
