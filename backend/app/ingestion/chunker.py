from langchain_text_splitters import RecursiveCharacterTextSplitter

def split_pages(pages: list):
    """
    Split extracted pages into overlapping chunks.

    Each chunk retains its original page number.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = []

    for page in pages:
        page_chunks = splitter.split_text(page["text"])

        for chunk_number, chunk in enumerate(page_chunks):
            chunks.append({
                "text": chunk,
                "metadata": {
                    "page": page["page"],
                    "chunk": chunk_number
                }
            })

    return chunks