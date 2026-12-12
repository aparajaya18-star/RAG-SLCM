import re

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ingestion.plan import key, repeated_lines

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
MIN_CHARS = 30
MAX_MERGED_PAGES = 3
MIN_PAGES_FOR_BOILERPLATE = 5
MAX_BOILERPLATE_CHARS = 80
MIN_KEPT_SHARE = 0.5

def strip_boilerplate(pages: list):
    """Remove short lines that repeat across many pages, such as slide footers and page numbers."""
    if len(pages) < MIN_PAGES_FOR_BOILERPLATE:
        return pages

    split = [[line.strip() for line in page["text"].splitlines() if line.strip()] for page in pages]
    repeats = repeated_lines(split)
    cleaned = []

    for page, lines in zip(pages, split):
        kept = [line for line in lines if len(line) > MAX_BOILERPLATE_CHARS or key(line) not in repeats]
        if kept:
            cleaned.append({"page": page["page"], "text": "\n".join(kept)})

    kept_size = sum(len(page["text"]) for page in cleaned)
    if kept_size < MIN_KEPT_SHARE * sum(len(page["text"]) for page in pages):
        return pages

    return cleaned

def normal(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()

def split_pages(pages: list):
    """
    Split extracted pages into chunks, pack short neighbouring ones together and drop repeats.

    Each chunk keeps the page number where it starts.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    pieces, seen = [], set()
    for page in strip_boilerplate(pages):
        for piece in splitter.split_text(page["text"]):
            fingerprint = normal(piece)
            if fingerprint not in seen:
                seen.add(fingerprint)
                pieces.append((page["page"], piece))

    packed = []
    for page, text in pieces:
        if packed:
            last = packed[-1]
            joined = len(last["text"]) + 2 + len(text)
            if joined <= CHUNK_SIZE and page - last["page"] < MAX_MERGED_PAGES:
                last["text"] += "\n\n" + text
                continue
        packed.append({"page": page, "text": text})

    chunks, counters = [], {}
    for item in packed:
        if len(normal(item["text"])) < MIN_CHARS and len(packed) > 1:
            continue
        number = counters.get(item["page"], 0)
        counters[item["page"]] = number + 1
        chunks.append({
            "text": item["text"],
            "metadata": {"page": item["page"], "chunk": number}
        })

    return chunks
