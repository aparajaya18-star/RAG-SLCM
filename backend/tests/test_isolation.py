from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app import config, main
from app.db import get_db, migrate
from app.models import Assessment, Document
from app.routers import sessions

USERS = {"key-a": "alice", "key-b": "bob"}
A = {"X-Access-Key": "key-a"}
B = {"X-Access-Key": "key-b"}


def client():
    return TestClient(main.app)


def db():
    return next(main.app.dependency_overrides[get_db]())


def add_document(owner, doc_id, subject_id=None):
    session = db()
    session.add(Document(
        id=doc_id, filename=f"{doc_id}.pdf", pages=1, chunks=1,
        owner=owner, subject_id=subject_id
    ))
    session.commit()


def test_parse_users():
    assert config.parse_users("Alice:k1, bob : k2,broken,:nokey") == {"k1": "alice", "k2": "bob"}


def test_key_required_and_health_open():
    with patch.object(config, "USERS", USERS):
        c = client()
        assert c.get("/documents").status_code == 401
        assert c.get("/documents", headers={"X-Access-Key": "nope"}).status_code == 401
        assert c.get("/documents", headers=A).status_code == 200
        assert c.get("/documents?key=key-b").status_code == 200
        assert c.get("/health").status_code == 200
        assert c.get("/me", headers=B).json() == {"user": "bob", "guest": False}


def test_subjects_and_plans_are_private():
    with patch.object(config, "USERS", USERS):
        c = client()
        subject = c.post("/subjects", json={"name": "Physics"}, headers=A).json()["subject_id"]

        assert len(c.get("/subjects", headers=A).json()["subjects"]) == 1
        assert c.get("/subjects", headers=B).json()["subjects"] == []

        for method, url, body in (
            ("get", f"/subjects/{subject}", None),
            ("patch", f"/subjects/{subject}", {"name": "x"}),
            ("delete", f"/subjects/{subject}", None),
            ("get", f"/subjects/{subject}/plan", None),
            ("put", f"/subjects/{subject}/plan", {"lines": ["secret topic"]}),
            ("delete", f"/subjects/{subject}/plan", None),
            ("get", f"/course-plans/{subject}", None),
            ("delete", f"/course-plans/{subject}", None),
        ):
            response = getattr(c, method)(url, headers=B, **({"json": body} if body else {}))
            assert response.status_code == 404, (method, url)

        assert c.get(f"/subjects/{subject}", headers=A).status_code == 200


def test_chats_are_private():
    with patch.object(config, "USERS", USERS):
        c = client()
        subject = c.post("/subjects", json={"name": "Maths"}, headers=A).json()["subject_id"]
        session = c.post("/sessions", json={"subject_id": subject}, headers=A).json()["session_id"]

        assert c.get("/sessions", headers=B).json()["sessions"] == []
        assert c.post("/sessions", json={"subject_id": subject}, headers=B).status_code == 404

        for method, url, body in (
            ("get", f"/sessions/{session}", None),
            ("patch", f"/sessions/{session}", {"title": "mine now"}),
            ("delete", f"/sessions/{session}", None),
            ("post", f"/sessions/{session}/ask", {"question": "hi"}),
        ):
            response = getattr(c, method)(url, headers=B, **({"json": body} if body else {}))
            assert response.status_code == 404, (method, url)

        assert len(c.get("/sessions", headers=A).json()["sessions"]) == 1


def test_documents_are_private_and_retrieval_is_scoped():
    add_document("alice", "doc-a")
    add_document("bob", "doc-b")

    with patch.object(config, "USERS", USERS):
        c = client()
        assert [d["document_id"] for d in c.get("/documents", headers=A).json()["documents"]] == ["doc-a"]
        assert [d["document_id"] for d in c.get("/documents", headers=B).json()["documents"]] == ["doc-b"]

        for method, url in (
            ("get", "/documents/doc-a"),
            ("patch", "/documents/doc-a"),
            ("delete", "/documents/doc-a"),
            ("get", "/documents/doc-a/file"),
        ):
            kwargs = {"json": {"document_type": "pyq"}} if method == "patch" else {}
            assert getattr(c, method)(url, headers=B, **kwargs).status_code == 404, url

        a_session = c.post("/sessions", json={}, headers=A).json()["session_id"]
        b_session = c.post("/sessions", json={}, headers=B).json()["session_id"]
        answer = {"answer": "ok", "sources": []}

        with patch.object(sessions, "answer_question", return_value=answer) as ask:
            c.post(f"/sessions/{a_session}/ask", json={"question": "q"}, headers=A)
            assert ask.call_args.kwargs["selected_document_ids"] == ["doc-a"]

            c.post(f"/sessions/{b_session}/ask", json={"question": "q"}, headers=B)
            assert ask.call_args.kwargs["selected_document_ids"] == ["doc-b"]

            c.post(
                f"/sessions/{b_session}/ask",
                json={"question": "q", "document_ids": ["doc-a"]},
                headers=B
            )
            assert ask.call_args.kwargs["selected_document_ids"] == []

        stolen = c.post("/practice/mcq", json={"document_ids": ["doc-a"]}, headers=B)
        assert stolen.status_code == 400


def test_moving_into_someone_elses_subject_is_blocked():
    add_document("bob", "doc-b")

    with patch.object(config, "USERS", USERS):
        c = client()
        subject = c.post("/subjects", json={"name": "Alice only"}, headers=A).json()["subject_id"]
        assert c.patch("/documents/doc-b", json={"subject_id": subject}, headers=B).status_code == 404


def test_practice_is_private():
    session = db()
    session.add(Assessment(
        id="quiz-a", owner="alice", kind="mcq", title="t", config={},
        content={"questions": [{"correct_index": 0}]}
    ))
    session.commit()

    with patch.object(config, "USERS", USERS):
        c = client()
        assert [a["assessment_id"] for a in c.get("/practice", headers=A).json()["assessments"]] == ["quiz-a"]
        assert c.get("/practice", headers=B).json()["assessments"] == []

        for method, url, body in (
            ("get", "/practice/quiz-a", None),
            ("get", "/practice/quiz-a/attempts", None),
            ("post", "/practice/quiz-a/attempts", {"answers": [0]}),
            ("patch", "/practice/quiz-a", {"subject_id": None}),
            ("delete", "/practice/quiz-a", None),
        ):
            response = getattr(c, method)(url, headers=B, **({"json": body} if body else {}))
            assert response.status_code == 404, (method, url)

        assert c.post("/practice/quiz-a/attempts", json={"answers": [0]}, headers=A).status_code == 200


def test_migration_assigns_existing_rows(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")

    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE subjects (id VARCHAR PRIMARY KEY, name VARCHAR)"))
        connection.execute(text("CREATE TABLE study_sessions (id VARCHAR PRIMARY KEY)"))
        connection.execute(text(
            "CREATE TABLE documents (id VARCHAR PRIMARY KEY, filename VARCHAR, pages INT, chunks INT)"
        ))
        connection.execute(text("CREATE TABLE assessments (id VARCHAR PRIMARY KEY)"))
        connection.execute(text("INSERT INTO subjects VALUES ('s1', 'Old subject')"))
        connection.execute(text("INSERT INTO documents VALUES ('d1', 'old.pdf', 1, 1)"))

    migrate(engine, "alice")
    migrate(engine, "bob")

    with engine.connect() as connection:
        assert connection.execute(text("SELECT owner FROM subjects")).scalar() == "alice"
        assert connection.execute(text("SELECT owner FROM documents")).scalar() == "alice"
        assert connection.execute(text("SELECT document_type FROM documents")).scalar() == "material"
