import os
from pathlib import Path
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from app.embeddings.limits import EmbeddingLimit, estimate_tokens, pacer

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_PATH)

MODEL_NAME = "gemini-embedding-001"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
RETRY_DELAYS = (5, 15, 30, 45)
BATCH_SIZE = 20

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("GEMINI_API_KEY not found in environment variables")

client = genai.Client()


def is_daily_limit(error: genai_errors.APIError) -> bool:
    return error.code == 429 and "perday" in str(error).lower().replace(" ", "").replace("_", "")


def _embed_batch_with_retry(
    batch: list[str],
    task_type: str,
):
    """Call Gemini embeddings API, pacing requests and waiting out transient limits."""
    for attempt in range(len(RETRY_DELAYS) + 1):
        if len(batch) > 1:
            pacer.wait(len(batch), estimate_tokens(batch))
        else:
            pacer.record(1, estimate_tokens(batch))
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
            if is_daily_limit(error):
                raise EmbeddingLimit(
                    "The daily embedding allowance of the AI service is used up. "
                    "It resets at midnight Pacific time."
                ) from error
            if error.code in RETRYABLE_STATUS_CODES and attempt < len(RETRY_DELAYS):
                delay = RETRY_DELAYS[attempt]
                pacer.cool_down(delay)
                time.sleep(delay)
                continue
            raise
        except (OSError, TimeoutError):
            if attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
                continue
            raise


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
    progress=None
) -> list[list[float]]:
    """
    Generate embeddings for a list of text inputs.

    Returns one embedding vector per input text. progress(done, total) is called after each batch.
    """

    if not texts:
        return []

    embeddings = []

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        batch_embeddings = _embed_batch_with_retry(batch, task_type)
        if len(batch_embeddings) != len(batch):
            raise RuntimeError(
                f"Expected {len(batch)} embeddings, received {len(batch_embeddings)}."
            )
        embeddings.extend(batch_embeddings)
        if progress:
            progress(len(embeddings), len(texts))

    return embeddings
