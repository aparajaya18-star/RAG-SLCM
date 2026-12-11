from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main
from app.generation import answer_generator
from app.routers import sessions, subjects


def make_client():
    return TestClient(main.app)


def test_plan_items_roundtrip(tmp_path):
    client = make_client()
    subject = client.post("/subjects", json={"name": "Physics"}).json()["subject_id"]

    with patch.object(subjects, "PLAN_DIR", tmp_path):
        assert client.get(f"/subjects/{subject}/plan").json() == {"items": [], "has_pdf": False}

        saved = client.put(
            f"/subjects/{subject}/plan",
            json={"lines": ["Unit 1: Waves", "  ", "Unit 1: Waves", "Unit 2: Optics", "x"]}
        ).json()
        assert [i["text"] for i in saved["items"]] == ["Unit 1: Waves", "Unit 2: Optics"]

        item_id = saved["items"][0]["item_id"]
        assert client.patch(f"/subjects/{subject}/plan/{item_id}", json={"done": True}).json()["done"] is True
        assert client.get(f"/subjects/{subject}/plan").json()["items"][0]["done"] is True
        assert client.patch(f"/subjects/{subject}/plan/9999", json={"done": True}).status_code == 404

        (tmp_path / f"{subject}.pdf").write_bytes(b"%PDF-")
        assert client.get(f"/subjects/{subject}/plan").json()["has_pdf"] is True

        cleared = client.delete(f"/subjects/{subject}/plan").json()
        assert cleared == {"items": [], "has_pdf": False}


def test_deleting_subject_removes_plan(tmp_path):
    client = make_client()
    subject = client.post("/subjects", json={"name": "Maths"}).json()["subject_id"]

    with patch.object(subjects, "PLAN_DIR", tmp_path):
        client.put(f"/subjects/{subject}/plan", json={"lines": ["Limits"]})
        assert client.delete(f"/subjects/{subject}").status_code == 200
        assert client.get(f"/subjects/{subject}/plan").status_code == 404


def test_study_markdown_formats():
    result = {"items": [
        {"front": "Waves", "back": "Energy transfer", "relation": "", "cite": "S1"}
    ], "sources": []}

    assert answer_generator.study_markdown(result, "Quiz") == "**1. Waves**\n\nAnswer: Energy transfer [S1]"
    assert answer_generator.study_markdown(result, "Socratic").endswith("Hint: Energy transfer [S1]")
    assert answer_generator.study_markdown(result, "Tutor") == "### Waves\n\nEnergy transfer [S1]"
    assert "→ relates to →" in answer_generator.study_markdown(result, "Concept map")
    assert answer_generator.study_markdown({"insufficient": True, "answer": "No."}, "Quiz") == "No."


def test_session_ask_with_mode_saves_message():
    client = make_client()
    session = client.post("/sessions", json={}).json()["session_id"]
    turn = {
        "answer": "**Q?**\n\n:::hint\nThink.\n:::",
        "sources": [{"id": "S1", "document_id": "d", "filename": "n.pdf", "page": 1, "excerpt": "e"}]
    }

    with patch.object(sessions, "socratic", return_value=turn) as socratic, patch.object(sessions, "tutor") as tutor:
        response = client.post(
            f"/sessions/{session}/ask",
            json={"question": "Waves", "mode": "Socratic", "level": "Beginner"}
        )

    assert response.status_code == 200
    assert response.json()["answer"] == turn["answer"]
    assert socratic.call_args.args[2] == "Beginner"
    tutor.assert_not_called()

    messages = client.get(f"/sessions/{session}").json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["sources"][0]["id"] == "S1"


def test_session_ask_tutor_gets_history():
    client = make_client()
    session = client.post("/sessions", json={}).json()["session_id"]
    reply = {"answer": "Explained.", "sources": []}

    with patch.object(sessions, "tutor", return_value=reply) as tutor:
        client.post(f"/sessions/{session}/ask", json={"question": "first", "mode": "Tutor"})
        client.post(f"/sessions/{session}/ask", json={"question": "second", "mode": "Tutor"})

    history = tutor.call_args.args[3]
    assert [m["content"] for m in history] == ["first", "Explained."]


def test_session_ask_rejects_unknown_mode():
    client = make_client()
    session = client.post("/sessions", json={}).json()["session_id"]
    response = client.post(f"/sessions/{session}/ask", json={"question": "x", "mode": "Nope"})
    assert response.status_code == 422

def test_session_ask_rejects_modes_that_belong_elsewhere():
    client = make_client()
    session = client.post("/sessions", json={}).json()["session_id"]

    for mode in ("Quiz", "Mock exam", "Flashcards", "Revision sheet", "Concept map"):
        response = client.post(f"/sessions/{session}/ask", json={"question": "x", "mode": mode})
        assert response.status_code == 422
