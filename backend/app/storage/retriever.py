from app.embeddings.embedder import embed_texts
from app.storage.chroma_store import collection

def retrieve_chunks(
    query: str,
    top_k: int = 5,
    selected_document_ids: list[str] | None = None
):
    """
    Retrieve relevant chunks, optionally restricted to selected documents.

    None means search all documents.
    An empty list means search no documents.
    """

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    where = None

    if selected_document_ids is not None:
        # Remove duplicate IDs while preserving order.
        selected_document_ids = list(dict.fromkeys(selected_document_ids))

        if not selected_document_ids:
            return []

        where = {
            "document_id": {"$in": selected_document_ids}
        }

        matching_records = collection.get(
            where=where,
            include=["metadatas"]
        )
        matching_count = len(matching_records["ids"])

    else:
        matching_count = collection.count()

    # Avoid querying an empty collection.
    if matching_count == 0:
        return []

    query_embedding = embed_texts(
        [query],
        task_type="RETRIEVAL_QUERY"
    )[0]

    query_args = {
        "query_embeddings": [query_embedding],
        "n_results": min(top_k, matching_count),
        "include": ["documents", "metadatas", "distances"]
    }

    if where is not None:
        query_args["where"] = where

    results = collection.query(**query_args)

    retrieved = []

    for i, text in enumerate(results["documents"][0]):
        retrieved.append({
            "text": text,
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        })

    return retrieved