from app.storage.retriever import retrieve_chunks

query = "What problem does the research paper address?"

results = retrieve_chunks(query, top_k=5)

for i, result in enumerate(results, start=1):
    print(f"\nResult {i}")
    print("Source:", result["metadata"]["source"])
    print("Page:", result["metadata"]["page"])
    print("Distance:", result["distance"])
    print("Text:", result["text"][:300])