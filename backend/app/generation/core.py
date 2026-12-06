import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()
client = genai.Client()

MODEL_NAME = os.getenv("GEMINI_GENERATION_MODEL", "gemini-3.1-flash-lite")

def generate_text(prompt: str, temperature: float = 0.2, max_tokens: int = 1500) -> str:
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens
        )
    )
    return response.text or ""

def generate_structured(
    prompt: str,
    schema: type[BaseModel],
    temperature: float = 0.4,
    max_tokens: int = 8000
):
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
            response_mime_type="application/json",
            response_schema=schema
        )
    )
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