import logging
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

from app.generation.errors import GenerationBusy, is_missing_model, is_transient

load_dotenv()
client = genai.Client()

log = logging.getLogger("app.generation")

MODEL_NAME = os.getenv("GEMINI_GENERATION_MODEL", "gemini-3.1-flash-lite")
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
PRIMARY_TRIES = 3
FALLBACK_TRIES = 2
SLEEP = time.sleep

MATH_RULE = "Write every mathematical or scientific expression, symbol and unit in LaTeX between single dollar signs, such as $\\eta$ or $E = mc^2$. Never write a dollar sign for any other reason."

def generate(contents, config):
    models = [MODEL_NAME]
    if FALLBACK_MODEL and FALLBACK_MODEL != MODEL_NAME:
        models.append(FALLBACK_MODEL)

    last = None
    for position, model in enumerate(models):
        tries = PRIMARY_TRIES if position == 0 else FALLBACK_TRIES
        for attempt in range(tries):
            try:
                return client.models.generate_content(model=model, contents=contents, config=config)
            except Exception as error:
                if not (is_transient(error) or is_missing_model(error)) and position == 0:
                    raise
                last = error
                log.warning("Gemini call to %s failed (try %d): %s", model, attempt + 1, error)
                if not is_transient(error):
                    break
                if attempt < tries - 1:
                    SLEEP(1.5 * (attempt + 1))

    raise GenerationBusy() from last

def generate_text(prompt: str, temperature: float = 0.2, max_tokens: int = 1500) -> str:
    response = generate(prompt, types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens
    ))
    return response.text or ""

def generate_structured(
    prompt: str,
    schema: type[BaseModel],
    temperature: float = 0.4,
    max_tokens: int = 8000
):
    response = generate(prompt, types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
        response_mime_type="application/json",
        response_schema=schema
    ))
    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")
    return schema.model_validate_json(response.text)

def build_context(chunks: list):
    context_parts = []
    sources = []

    for index, chunk in enumerate(chunks, start=1):
        metadata = chunk["metadata"]

        source = {
            "id": f"S{index}",
            "document_id": metadata["document_id"],
            "filename": metadata["source"],
            "page": metadata["page"],
            "chunk": metadata["chunk"],
            "excerpt": chunk["text"][:300]
        }
        sources.append(source)

        context_parts.append(
            f"[S{index}]\n"
            f"Source: {source['filename']}\n"
            f"Page: {source['page']}\n"
            f"Content:\n{chunk['text']}"
        )

    return "\n\n".join(context_parts), sources

def format_history(history: list | None, limit: int = 6) -> str:
    lines = []
    for message in (history or [])[-limit:]:
        speaker = "Student" if message["role"] == "user" else "Tutor"
        lines.append(f"{speaker}: {message['content'][:800]}")
    return "\n".join(lines)