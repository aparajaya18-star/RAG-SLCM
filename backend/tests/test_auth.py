"""Account isolation tests use temporary local data and mocked generation."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from app import auth, main

class AccountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        for target, name, value in [(auth, "DB_PATH", Path(self.temp.name)/"accounts.sqlite3"), (main, "UPLOAD_DIR", Path(self.temp.name))]:
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.alice, self.bob = self.client(), self.client()
        for client, user in [(self.alice, "alice"), (self.bob, "bob")]:
            self.assertEqual(client.post("/auth/register", json={"user_id":user, "password":"correct-password", "confirm_password":"correct-password", "name":"Student"}).status_code, 200)
        self.doc = str(uuid4())
        auth.claim("alice", "document", self.doc)
        (Path(self.temp.name)/(self.doc+"_private.pdf")).write_bytes(b"%PDF-private")

    def client(self):
        return TestClient(main.app, headers={"X-Requested-With":"RAG-SLCM"})

    def test_registration_and_existing_profile(self):
        body = dict(user_id="00123", name="  Maya Sen  ", password="test-password", confirm_password="different-password")
        client = self.client()
        self.assertEqual(client.post("/auth/register", json=body).status_code, 400)
        body["confirm_password"] = body["password"]
        self.assertEqual(client.post("/auth/register", json=body).status_code, 200)
        self.assertEqual(client.get("/auth/me").json(), {"user_id":"00123", "name":"Maya Sen"})
        with auth.database() as db:
            db.execute("DELETE FROM profiles WHERE user_id='alice'")
        self.assertIsNone(self.alice.get("/auth/me").json()["name"])
        self.assertEqual(self.alice.put("/auth/profile", json={"name":"Alice"}).status_code, 200)
        self.assertEqual(self.alice.get("/auth/me").json()["name"], "Alice")

    def test_credentials_and_revocation(self):
        self.assertEqual(self.client().post("/auth/register", json={"user_id":"ALICE", "password":"another-password", "confirm_password":"another-password", "name":"Student"}).status_code, 409)
        with auth.database() as db:
            self.assertNotIn("correct-password", db.execute("SELECT password FROM users WHERE id='alice'").fetchone()[0])
        cookie = self.alice.cookies.get(auth.COOKIE)
        self.alice.post("/auth/logout")
        self.alice.cookies.set(auth.COOKIE, cookie)
        self.assertEqual(self.alice.get("/auth/me").status_code, 401)
        fresh = self.client()
        self.assertEqual(fresh.post("/auth/login", json={"user_id":"alice", "password":"wrong-password"}).status_code, 401)
        response = fresh.post("/auth/login", json={"user_id":"ALICE", "password":"correct-password"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertEqual(fresh.get("/auth/me").json()["user_id"], "alice")

    def test_pdf_access(self):
        self.assertEqual(self.alice.get(f"/documents/{self.doc}/pdf").status_code, 200)
        for client, expected in [(self.client(), 401), (self.bob, 404)]:
            for suffix in ["", "/pdf"]:
                self.assertEqual(client.get(f"/documents/{self.doc}{suffix}").status_code, expected)
            with patch.object(main, "delete_document") as delete:
                self.assertEqual(client.delete(f"/documents/{self.doc}").status_code, expected)
                delete.assert_not_called()
        with patch.object(main, "list_documents", return_value=[{"document_id":self.doc}, {"document_id":"legacy"}]):
            self.assertEqual(self.bob.get("/documents").json(), {"documents":[]})
            self.assertEqual(self.alice.get("/documents").json(), {"documents":[{"document_id":self.doc}]})
        self.assertEqual(self.alice.get(f"/documents/{self.doc}/pdf").headers["cache-control"], "no-store")

    def test_retrieval_scope(self):
        with patch.object(main, "answer_question", return_value={"answer":"ok"}) as answer:
            self.assertEqual(self.bob.post("/chat/ask", json={"question":"hi", "document_ids":[self.doc]}).status_code, 404)
            answer.assert_not_called()
            self.bob.post("/chat/ask", json={"question":"hi"})
            self.assertEqual(answer.call_args.kwargs["selected_document_ids"], [])
            self.alice.post("/chat/ask", json={"question":"hi"})
            self.assertEqual(answer.call_args.kwargs["selected_document_ids"], [self.doc])
        with patch.object(main, "study") as study:
            self.assertEqual(self.bob.post("/chat/ask", json={"mode":"Tutor", "question":"hi", "document_ids":[self.doc]}).status_code, 404)
            study.assert_not_called()

    def test_private_chats(self):
        private = [{"id":str(uuid4()), "messages":[{"content":"private chat"}]}]
        self.assertEqual(self.alice.put("/workspace/sessions", json={"value":private}).status_code, 200)
        self.assertEqual(self.alice.get("/workspace").json()["sessions"], private)
        self.assertEqual(self.bob.get("/workspace?user_id=alice").json(), {})
        self.bob.put("/workspace/sessions", json={"value":[], "user_id":"alice"})
        self.assertEqual(self.alice.get("/workspace").json()["sessions"], private)
        self.assertEqual(self.client().get("/workspace").status_code, 401)
        self.assertEqual(self.alice.put("/workspace/sessions", json={"value":[]}, headers={"X-User-ID":"bob"}).status_code, 401)

    def test_plan_progress_and_csrf(self):
        key = str(uuid4())
        auth.claim("alice", "plan", key)
        directory = Path(self.temp.name)/"plans"
        directory.mkdir()
        (directory/(key+".pdf")).write_bytes(b"%PDF-private")
        self.assertEqual(self.alice.get("/course-plans/"+key).status_code, 200)
        for method in ["get", "delete", "put"]:
            kwargs = {"files":{"file":("plan.pdf", b"%PDF-other")}} if method=="put" else {}
            self.assertEqual(getattr(self.bob, method)("/course-plans/"+key, **kwargs).status_code, 404)
        job = uuid4()
        main.stages[("alice",job)] = "Indexing passages"
        self.addCleanup(main.stages.pop, ("alice",job), None)
        self.assertEqual(self.bob.get("/processing/"+str(job)).json(), {"stage":None})
        self.assertEqual(TestClient(main.app).post("/auth/logout").status_code, 403)
        response = self.client().options("/auth/login", headers={"Origin":"https://untrusted.example", "Access-Control-Request-Method":"POST", "Access-Control-Request-Headers":"X-Requested-With"})
        self.assertEqual(response.status_code, 400)

    def test_expiry_and_throttle(self):
        with auth.database() as db:
            db.execute("UPDATE sessions SET expires=0 WHERE user_id='alice'")
            db.executemany("INSERT INTO attempts VALUES (?,?)", [("testclient", auth.time.time())]*20)
        self.assertEqual(self.alice.get("/documents").status_code, 401)
        self.assertEqual(self.client().post("/auth/login", json={"user_id":"alice", "password":"correct-password"}).status_code, 429)
