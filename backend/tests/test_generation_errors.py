from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from google.genai import errors

from app import config, main
from app.generation import core
from app.generation.errors import BUSY_MESSAGE, GenerationBusy, http_error
from app.routers import sessions


def api_error(code, kind=errors.ServerError):
    return kind(code, {"error": {"code": code, "message": "x", "status": "S"}})


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    monkeypatch.setattr(core, "SLEEP", lambda seconds: None)
    monkeypatch.setattr(core, "MODEL_NAME", "primary")
    monkeypatch.setattr(core, "FALLBACK_MODEL", "backup")


def run(side_effect):
    calls = []

    def fake(model, contents, config):
        calls.append(model)
        step = side_effect[len(calls) - 1]
        if isinstance(step, Exception):
            raise step
        return step

    with patch.object(core.client.models, "generate_content", side_effect=fake):
        try:
            return core.generate("hi", None), calls
        except Exception as error:
            return error, calls


def test_transient_error_is_retried_on_the_same_model():
    reply = SimpleNamespace(text="ok")
    result, calls = run([api_error(503), reply])
    assert result is reply and calls == ["primary", "primary"]


def test_fallback_model_takes_over_when_primary_stays_down():
    reply = SimpleNamespace(text="ok")
    result, calls = run([api_error(503)] * 3 + [reply])
    assert result is reply and calls == ["primary"] * 3 + ["backup"]


def test_busy_error_when_both_models_are_down():
    result, calls = run([api_error(503)] * 5)
    assert isinstance(result, GenerationBusy)
    assert calls == ["primary"] * 3 + ["backup"] * 2


def test_missing_fallback_model_ends_in_busy_error():
    result, calls = run([api_error(503)] * 3 + [api_error(404, errors.ClientError)])
    assert isinstance(result, GenerationBusy) and len(calls) == 4


def test_real_client_errors_are_not_retried():
    result, calls = run([api_error(400, errors.ClientError)])
    assert isinstance(result, errors.ClientError) and calls == ["primary"]


def test_rate_limit_counts_as_busy():
    reply = SimpleNamespace(text="ok")
    result, calls = run([api_error(429, errors.ClientError), reply])
    assert result is reply and len(calls) == 2


def test_http_error_messages_hide_internals():
    busy = http_error(api_error(503), "Answer generation")
    assert busy.status_code == 503 and busy.detail == BUSY_MESSAGE
    assert http_error(GenerationBusy(), "Answer generation").status_code == 503
    failed = http_error(RuntimeError("secret key abc"), "Answer generation")
    assert failed.status_code == 500 and "secret" not in failed.detail
    assert failed.detail == "Answer generation failed. Please try again."


def test_endpoint_returns_friendly_busy_message_and_refunds():
    c = TestClient(main.app)
    session_id = c.post("/sessions", json={}).json()["session_id"]

    with patch.object(sessions, "answer_question", side_effect=GenerationBusy()):
        response = c.post(f"/sessions/{session_id}/ask", json={"question": "Q?"})

    assert response.status_code == 503
    assert response.json()["detail"] == BUSY_MESSAGE
    assert c.get("/usage").json()["used"] == 0
    assert c.get(f"/sessions/{session_id}").json()["messages"] == []
