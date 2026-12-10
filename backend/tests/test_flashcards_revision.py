from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import main
from app.db import get_db
from app.generation import practice as generation
from app.models import Document
from app.routers import practice

CHUNKS = [
    {"text": "Mitosis has four phases.", "metadata": {"document_id": "d1", "source": "bio.pdf", "page": 2, "chunk": 0}},
    {"text": "Cells divide to grow.", "metadata": {"document_id": "d1", "source": "bio.pdf", "page": 3, "chunk": 1}},
]


@pytest.fixture
def client():
    session = next(main.app.dependency_overrides[get_db]())
    session.add(Document(id="d1", filename="bio.pdf", pages=3, chunks=2, owner="local"))
    session.commit()
    with patch.object(practice, "gather_chunks", return_value=CHUNKS):
        yield TestClient(main.app)


def cards(*items):
    return generation.CardSet(cards=[
        generation.CardDraft(front=f, back=b, source_ids=s) for f, b, s in items
    ])


def test_flashcards_are_cleaned_deduplicated_and_saved(client):
    draft = cards(
        ("  What is mitosis? ", "Cell division   in four phases.", ["S1", "S9"]),
        ("what is mitosis?", "duplicate", ["S1"]),
        ("", "empty front", ["S1"]),
        ("Why do cells divide?", "To grow.", ["S2"]),
    )
    with patch.object(generation, "generate_structured", return_value=draft):
        response = client.post("/practice/flashcards", json={"document_ids": ["d1"], "count": 5})

    assert response.status_code == 200
    body = response.json()
    assert body["kind"] == "flashcards" and body["title"] == "Flashcards"
    assert body["content"]["cards"] == [
        {"front": "What is mitosis?", "back": "Cell division in four phases.", "source_ids": ["S1"]},
        {"front": "Why do cells divide?", "back": "To grow.", "source_ids": ["S2"]},
    ]
    assert [s["id"] for s in body["content"]["sources"]] == ["S1", "S2"]
    assert client.get("/usage").json()["used"] == 1


def test_flashcard_count_is_bounded(client):
    for count in (4, 41):
        assert client.post("/practice/flashcards", json={"document_ids": ["d1"], "count": count}).status_code == 422


def test_empty_generation_fails_cleanly_and_is_refunded(client):
    with patch.object(generation, "generate_structured", return_value=cards(("", "", []))):
        response = client.post("/practice/flashcards", json={"document_ids": ["d1"]})
    assert response.status_code == 500
    assert response.json()["detail"] == "Flashcard generation failed. Please try again."
    assert client.get("/usage").json()["used"] == 0


def test_flashcard_progress_is_saved_as_an_attempt(client):
    with patch.object(generation, "generate_structured", return_value=cards(("A?", "a", []), ("B?", "b", []), ("C?", "c", []))):
        made = client.post("/practice/flashcards", json={"document_ids": ["d1"]}).json()

    saved = client.post(f"/practice/{made['assessment_id']}/attempts", json={"known": [2, 0, 0, 9, -1]})
    assert saved.status_code == 200
    assert (saved.json()["score"], saved.json()["total"]) == (2, 3)
    assert client.get("/usage").json()["used"] == 1

    listed = client.get("/practice").json()["assessments"][0]
    assert listed["attempt_count"] == 1 and listed["best_percent"] == 67


def sheet(**overrides):
    section = generation.SheetSectionDraft(
        heading="Phases", key_points=["Prophase", " ", "Metaphase"],
        terms=[generation.TermDraft(term="Mitosis", meaning="Cell division."), generation.TermDraft(term="", meaning="x")],
        formulas=[generation.FormulaDraft(name="Rate", expression=" n = 2^t ", note="Growth")],
        pitfalls=["a", "b", "c", "d"], source_ids=["S1", "S7"]
    )
    empty = generation.SheetSectionDraft(heading="Empty", key_points=[], terms=[], formulas=[], pitfalls=[], source_ids=[])
    data = dict(title="  Cell   division ", overview=["Big picture"], sections=[section, empty], self_check=["Name the phases?"])
    data.update(overrides)
    return generation.SheetDraft(**data)


def test_revision_sheet_is_structured_and_cleaned(client):
    with patch.object(generation, "generate_structured", return_value=sheet()):
        response = client.post("/practice/revision", json={"document_ids": ["d1"]})

    assert response.status_code == 200
    body = response.json()
    assert body["kind"] == "revision" and body["title"] == "Cell division"
    content = body["content"]
    assert [s["heading"] for s in content["sections"]] == ["Phases"]
    section = content["sections"][0]
    assert section["key_points"] == ["Prophase", "Metaphase"]
    assert section["terms"] == [{"term": "Mitosis", "meaning": "Cell division."}]
    assert section["formulas"] == [{"name": "Rate", "expression": "n = 2^t", "note": "Growth"}]
    assert section["pitfalls"] == ["a", "b", "c"]
    assert section["source_ids"] == ["S1"]
    assert content["overview"] == ["Big picture"] and content["self_check"] == ["Name the phases?"]


def test_revision_sheet_has_no_attempts_and_no_charge_for_them(client):
    with patch.object(generation, "generate_structured", return_value=sheet()):
        made = client.post("/practice/revision", json={"document_ids": ["d1"], "topic": "Mitosis"}).json()

    assert made["title"] == "Revision: Mitosis"
    assert client.post(f"/practice/{made['assessment_id']}/attempts", json={}).status_code == 400
    assert client.get("/usage").json()["used"] == 1


def test_busy_service_gives_the_friendly_message(client):
    from app.generation.errors import BUSY_MESSAGE, GenerationBusy
    with patch.object(generation, "generate_structured", side_effect=GenerationBusy()):
        response = client.post("/practice/revision", json={"document_ids": ["d1"]})
    assert response.status_code == 503 and response.json()["detail"] == BUSY_MESSAGE
    assert client.get("/usage").json()["used"] == 0
