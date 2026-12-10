from datetime import timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import config, main
from app.access import utcnow
from app.db import get_db
from app.models import Assessment, AuthToken, ChatMessage, Document, StudySession, Subject
from app.quota import charge, usage_info
from app.routers import sessions


@pytest.fixture(autouse=True)
def auth_on(monkeypatch):
    monkeypatch.setattr(config, "AUTH_DISABLED", False)


def client():
    return TestClient(main.app)


def db():
    return next(main.app.dependency_overrides[get_db]())


def register(c, name="ada", password="correct horse"):
    return c.post("/auth/register", json={"username": name, "password": password})


def bearer(response):
    return {"X-Access-Key": response.json()["token"]}


def test_register_login_me_logout():
    c = client()
    created = register(c)
    assert created.status_code == 200
    assert created.json()["user"] == "ada" and created.json()["guest"] is False

    assert c.get("/me", headers=bearer(created)).json() == {"user": "ada", "guest": False}

    login = c.post("/auth/login", json={"username": "ADA ", "password": "correct horse"})
    assert login.status_code == 200
    headers = bearer(login)
    assert c.get("/me", headers=headers).json()["user"] == "ada"

    assert c.post("/auth/logout", headers=headers).json() == {"ok": True}
    assert c.get("/me", headers=headers).status_code == 401
    assert c.get("/me", headers=bearer(created)).status_code == 200


def test_password_is_hashed_and_wrong_password_rejected():
    c = client()
    register(c)
    from app.models import User
    stored = db().query(User).one().password_hash
    assert stored.startswith("scrypt$") and "correct horse" not in stored

    wrong = c.post("/auth/login", json={"username": "ada", "password": "nope-nope"})
    assert wrong.status_code == 401
    ghost = c.post("/auth/login", json={"username": "nobody", "password": "correct horse"})
    assert ghost.status_code == 401
    assert wrong.json() == ghost.json()


def test_registration_rules():
    c = client()
    assert register(c, "ab").status_code == 422
    assert register(c, "bad name!").status_code == 422
    assert register(c, "ada", "short").status_code == 422
    assert register(c, "guest-x").status_code == 409
    assert register(c, "admin").status_code == 409
    assert register(c, "ada").status_code == 200
    assert register(c, "Ada").status_code == 409


def test_legacy_keys_reserve_names_and_still_log_in():
    with patch.object(config, "USERS", {"legacy-key": "aparajaya"}):
        c = client()
        assert register(c, "aparajaya").status_code == 409
        assert c.get("/me", headers={"X-Access-Key": "legacy-key"}).json()["user"] == "aparajaya"
        login = c.post("/auth/login", json={"username": "aparajaya", "password": "legacy-key"})
        assert login.status_code == 200
        assert c.get("/me", headers=bearer(login)).json()["user"] == "aparajaya"
        assert c.post("/auth/login", json={"username": "aparajaya", "password": "wrong-key"}).status_code == 401


def test_login_is_throttled():
    c = client()
    register(c)
    for _ in range(5):
        assert c.post("/auth/login", json={"username": "ada", "password": "wrong-pass"}).status_code == 401
    assert c.post("/auth/login", json={"username": "ada", "password": "correct horse"}).status_code == 429


def test_two_accounts_never_see_each_other():
    c = client()
    a, b = bearer(register(c, "alice")), bearer(register(c, "bobby"))
    subject = c.post("/subjects", json={"name": "Physics"}, headers=a).json()["subject_id"]
    session = c.post("/sessions", json={}, headers=a).json()["session_id"]

    assert c.get("/subjects", headers=b).json()["subjects"] == []
    assert c.get("/sessions", headers=b).json()["sessions"] == []
    assert c.get(f"/sessions/{session}", headers=b).status_code == 404
    assert c.get(f"/subjects/{subject}", headers=b).status_code == 404
    assert len(c.get("/subjects", headers=a).json()["subjects"]) == 1


def test_expired_token_is_rejected():
    c = client()
    created = register(c)
    session = db()
    session.query(AuthToken).update({"expires_at": utcnow() - timedelta(minutes=1)})
    session.commit()
    assert c.get("/me", headers=bearer(created)).status_code == 401


def test_guest_gets_a_temporary_identity():
    c = client()
    guest = c.post("/auth/guest")
    assert guest.status_code == 200
    body = guest.json()
    assert body["guest"] is True and body["user"].startswith("guest-")
    assert c.get("/me", headers=bearer(guest)).json()["guest"] is True
    assert db().query(AuthToken).one().guest is True


def test_guest_data_is_wiped_on_logout():
    c = client()
    guest = bearer(c.post("/auth/guest"))
    owner = c.get("/me", headers=guest).json()["user"]
    c.post("/subjects", json={"name": "Temp"}, headers=guest)
    c.post("/sessions", json={}, headers=guest)
    session = db()
    session.add(Document(id="d1", filename="a.pdf", pages=1, chunks=1, owner=owner))
    session.add(Assessment(owner=owner, kind="mcq", title="t", config={}, content={}))
    chat = session.query(StudySession).one()
    session.add(ChatMessage(session_id=chat.id, role="user", content="hello"))
    session.commit()

    with patch("app.guests.delete_document") as chroma:
        assert c.post("/auth/logout", headers=guest).status_code == 200
        chroma.assert_called_once_with("d1")

    session = db()
    for model in (Subject, StudySession, Document, Assessment, AuthToken, ChatMessage):
        assert session.query(model).count() == 0
    assert c.get("/me", headers=guest).status_code == 401


def test_expired_guests_are_purged_and_users_are_kept():
    c = client()
    guest = bearer(c.post("/auth/guest"))
    user = bearer(register(c, "keeper"))
    c.post("/subjects", json={"name": "Temp"}, headers=guest)
    c.post("/subjects", json={"name": "Mine"}, headers=user)

    session = db()
    session.query(AuthToken).filter(AuthToken.guest.is_(True)).update(
        {"expires_at": utcnow() - timedelta(minutes=1)}
    )
    session.commit()

    from app.guests import purge_guests
    with patch("app.guests.delete_document"):
        assert purge_guests(db()) == 1

    names = [s.name for s in db().query(Subject).all()]
    assert names == ["Mine"]
    assert c.get("/me", headers=user).status_code == 200


def test_guest_document_cap(monkeypatch):
    monkeypatch.setattr(config, "GUEST_DOCS", 1)
    c = client()
    guest = bearer(c.post("/auth/guest"))
    owner = c.get("/me", headers=guest).json()["user"]
    session = db()
    session.add(Document(id="d1", filename="a.pdf", pages=1, chunks=1, owner=owner))
    session.commit()
    sent = c.post("/documents/upload", files={"file": ("b.pdf", b"%PDF-1.4")}, headers=guest)
    assert sent.status_code == 403


def ask(c, headers, session_id):
    return c.post(f"/sessions/{session_id}/ask", json={"question": "Q?"}, headers=headers)


def test_quota_warns_at_45_and_blocks_at_50():
    c = client()
    headers = bearer(register(c))
    session_id = c.post("/sessions", json={}, headers=headers).json()["session_id"]

    with patch.object(sessions, "answer_question", return_value={"answer": "A", "sources": []}):
        for _ in range(44):
            assert ask(c, headers, session_id).status_code == 200
        assert c.get("/usage", headers=headers).json()["warn"] is False

        assert ask(c, headers, session_id).status_code == 200
        info = c.get("/usage", headers=headers).json()
        assert info["used"] == 45 and info["remaining"] == 5 and info["warn"] is True

        for _ in range(5):
            assert ask(c, headers, session_id).status_code == 200
        blocked = ask(c, headers, session_id)
        assert blocked.status_code == 429
        assert "50" in blocked.json()["detail"]

    assert c.get("/usage", headers=headers).json()["used"] == 50


def test_quota_is_per_user_and_refunded_on_failure():
    c = client()
    a, b = bearer(register(c, "alice")), bearer(register(c, "bobby"))
    sa = c.post("/sessions", json={}, headers=a).json()["session_id"]

    with patch.object(sessions, "answer_question", side_effect=RuntimeError("down")):
        assert ask(c, a, sa).status_code == 500
    assert c.get("/usage", headers=a).json()["used"] == 0

    with patch.object(sessions, "answer_question", return_value={"answer": "A", "sources": []}):
        assert ask(c, a, sa).status_code == 200
    assert c.get("/usage", headers=a).json()["used"] == 1
    assert c.get("/usage", headers=b).json()["used"] == 0


def test_empty_or_invalid_requests_do_not_spend_quota():
    c = client()
    headers = bearer(register(c))
    assert c.post("/sessions/missing/ask", json={"question": "Q?"}, headers=headers).status_code == 404
    session_id = c.post("/sessions", json={}, headers=headers).json()["session_id"]
    assert c.post(f"/sessions/{session_id}/ask", json={"question": "  "}, headers=headers).status_code == 400
    assert c.get("/usage", headers=headers).json()["used"] == 0


def test_guest_quota_follows_the_network_not_the_session(monkeypatch):
    monkeypatch.setattr(config, "GUEST_LIMIT", 2)
    c = client()
    first = bearer(c.post("/auth/guest"))
    second = bearer(c.post("/auth/guest"))
    session = db()
    for _ in range(2):
        charge(session, "ip:testclient")
    assert c.get("/usage", headers=first).json()["remaining"] == 0
    assert c.get("/usage", headers=second).json()["remaining"] == 0
    info = usage_info(session, "ip:testclient")
    assert info["guest"] is True and info["warn"] is True


def test_open_mode_skips_sign_in(monkeypatch):
    monkeypatch.setattr(config, "AUTH_DISABLED", True)
    c = client()
    assert c.get("/me").json() == {"user": "local", "guest": False}
    assert c.get("/auth/config").json()["open"] is True


def test_data_routes_need_a_session():
    c = client()
    for path in ("/documents", "/subjects", "/sessions", "/practice", "/usage"):
        assert c.get(path).status_code == 401
    assert c.get("/health").status_code == 200
    assert c.get("/auth/config").status_code == 200
