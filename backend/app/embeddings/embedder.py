import os
from pathlib import Path
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_PATH)

MODEL_NAME = "gemini-embedding-001"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
MAX_EMBED_RETRIES = 3

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("GEMINI_API_KEY not found in environment variables")

client = genai.Client()


def _embed_batch_with_retry(
    batch: list[str],
    task_type: str,
):
    """Call Gemini embeddings API with exponential backoff on transient failures."""
    for attempt in range(MAX_EMBED_RETRIES + 1):
        try:
            response = client.models.embed_content(
                model=MODEL_NAME,
                contents=batch,
                config=types.EmbedContentConfig(
                    task_type=task_type
                )
            )
            return [
                embedding.values
                for embedding in response.embeddings
            ]
        except genai_errors.APIError as error:
            if (
                error.code in RETRYABLE_STATUS_CODES
                and attempt < MAX_EMBED_RETRIES
            ):
                time.sleep(2 ** attempt)
                continue
            raise
        except (OSError, TimeoutError):
            if attempt < MAX_EMBED_RETRIES:
                time.sleep(2 ** attempt)
                continue
            raise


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

    # Process inputs in batches with retry protection against rate limits.
    batch_size = 20

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        batch_embeddings = _embed_batch_with_retry(batch, task_type)
        if len(batch_embeddings) != len(batch):
            raise RuntimeError(
                f"Expected {len(batch)} embeddings, received {len(batch_embeddings)}."
            )
        embeddings.extend(batch_embeddings)

    return embeddings