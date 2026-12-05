import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODEL_NAME = "gemini-embedding-001"

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("GEMINI_API_KEY not found in environment variables")

client = genai.Client()


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT"
) -> list[list[float]]:
    """
    Generate embeddings for a list of text inputs.

    Returns one embedding vector per input text.
    """

    if not texts:
        return []

    embeddings = []

    # Process inputs in small batches
    batch_size = 10

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]

        response = client.models.embed_content(
            model=MODEL_NAME,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type=task_type
            )
        )

        batch_embeddings = [
            embedding.values
            for embedding in response.embeddings
        ]

        embeddings.extend(batch_embeddings)

    return embeddings