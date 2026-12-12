from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import chromadb
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors

from app.embeddings import embedder
from app import main
from app.storage import chroma_store
import pymupdf


def _make_pdf_bytes(text: str | None = None, password: str | None = None) -> bytes:
    """Create an in-memory PDF for upload tests."""
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    if password:
        data = doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw=password,
            user_pw=password,
        )
    else:
        data = doc.tobytes()
    doc.close()
    return data


class UploadEndpointTests(unittest.TestCase):
    """Tests for PDF upload validation, cleanup, CORS, and batching."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.upload_dir = Path(self.temp_dir.name) / "uploads"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_client = chromadb.PersistentClient(
            path=str(Path(self.temp_dir.name) / "chroma_db")
        )
        self.test_collection = self.chroma_client.get_or_create_collection(
            name="test_course_materials",
            metadata={"hnsw:space": "cosine"},
        )
        self.upload_patch = patch.object(main, "UPLOAD_DIR", self.upload_dir)
        self.collection_patch = patch.object(
            chroma_store, "collection", self.test_collection
        )
        self.upload_patch.start()
        self.collection_patch.start()
        self.client = TestClient(main.app)

    def tearDown(self):
        self.collection_patch.stop()
        self.upload_patch.stop()
        self.temp_dir.cleanup()

    def test_upload_valid_pdf_and_cleanup_on_delete(self):
        pdf_bytes = _make_pdf_bytes("Lecture 1: Retrieval-Augmented Generation.")
        with patch.object(main, "embed_texts", return_value=[[0.1, 0.2, 0.3]]) as mock_embed:
            response = self.client.post(
                "/documents/upload",
                files={"file": ("notes\\lecture1.pdf", pdf_bytes, "application/pdf")},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["filename"], "lecture1.pdf")
        self.assertEqual(payload["pages"], 1)
        self.assertEqual(payload["chunks"], 1)
        mock_embed.assert_called_once()

        doc_id = payload["document_id"]
        saved_files = list(self.upload_dir.iterdir())
        self.assertEqual(len(saved_files), 1)
        self.assertEqual(saved_files[0].name, f"{doc_id}_lecture1.pdf")

        delete_response = self.client.delete(f"/documents/{doc_id}")
        self.assertEqual(delete_response.status_code, 200)
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_rejects_non_pdf_and_empty_file(self):
        non_pdf = self.client.post(
            "/documents/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        self.assertEqual(non_pdf.status_code, 400)

        empty_pdf = self.client.post(
            "/documents/upload",
            files={"file": ("empty.pdf", b"", "application/pdf")},
        )
        self.assertEqual(empty_pdf.status_code, 400)
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_rejects_textless_corrupt_and_encrypted_pdfs_without_orphan_files(self):
        scanned_pdf = _make_pdf_bytes(text=None)
        resp_scanned = self.client.post(
            "/documents/upload",
            files={"file": ("scanned.pdf", scanned_pdf, "application/pdf")},
        )
        self.assertEqual(resp_scanned.status_code, 422)
        self.assertEqual(list(self.upload_dir.iterdir()), [])

        resp_corrupt = self.client.post(
            "/documents/upload",
            files={"file": ("corrupt.pdf", b"not-a-valid-pdf", "application/pdf")},
        )
        self.assertEqual(resp_corrupt.status_code, 422)
        self.assertEqual(list(self.upload_dir.iterdir()), [])

        encrypted_pdf = _make_pdf_bytes(text="secret", password="pw")
        resp_encrypted = self.client.post(
            "/documents/upload",
            files={"file": ("locked.pdf", encrypted_pdf, "application/pdf")},
        )
        self.assertEqual(resp_encrypted.status_code, 422)
        self.assertIn("password-protected", resp_encrypted.json()["detail"].lower())
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_empty_chunks_or_embed_failure_cleans_up_uploaded_file(self):
        pdf_bytes = _make_pdf_bytes("Some extractable text.")

        with patch.object(main, "split_pages", return_value=[]):
            resp_empty_chunks = self.client.post(
                "/documents/upload",
                files={"file": ("empty_chunks.pdf", pdf_bytes, "application/pdf")},
            )
        self.assertEqual(resp_empty_chunks.status_code, 422)
        self.assertEqual(list(self.upload_dir.iterdir()), [])

        with patch.object(main, "embed_texts", side_effect=RuntimeError("API failure")):
            resp_embed_err = self.client.post(
                "/documents/upload",
                files={"file": ("fail_embed.pdf", pdf_bytes, "application/pdf")},
            )
        self.assertEqual(resp_embed_err.status_code, 500)
        self.assertEqual(list(self.upload_dir.iterdir()), [])

    def test_cors_allows_localhost_variants(self):
        for origin in (
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
        ):
            response = self.client.options(
                "/documents/upload",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.headers.get("access-control-allow-origin"),
                origin,
            )

    def test_embedder_retries_rate_limit_and_fails_fast_on_client_error(self):
        class FakeEmbedding:
            def __init__(self, values):
                self.values = values

        class FakeResponse:
            def __init__(self, vectors):
                self.embeddings = [FakeEmbedding(v) for v in vectors]

        rate_limit_err = genai_errors.APIError(429, {"error": {"message": "rate limit"}})
        with (
            patch.object(
                embedder.client.models,
                "embed_content",
                side_effect=[rate_limit_err, FakeResponse([[0.5, 0.6]])],
            ) as mock_call,
            patch.object(embedder.time, "sleep") as mock_sleep,
        ):
            vectors = embedder.embed_texts(["chunk one"])

        self.assertEqual(vectors, [[0.5, 0.6]])
        self.assertEqual(mock_call.call_count, 2)
        mock_sleep.assert_called_once_with(embedder.RETRY_DELAYS[0])

        bad_req_err = genai_errors.APIError(400, {"error": {"message": "bad request"}})
        with (
            patch.object(
                embedder.client.models,
                "embed_content",
                side_effect=bad_req_err,
            ) as mock_bad,
            patch.object(embedder.time, "sleep") as mock_no_sleep,
        ):
            with self.assertRaises(genai_errors.APIError):
                embedder.embed_texts(["chunk one"])
        self.assertEqual(mock_bad.call_count, 1)
        mock_no_sleep.assert_not_called()

    def test_store_chunks_batches_large_upserts(self):
        chunks = [
            {"text": f"chunk {i}", "metadata": {"page": 1, "chunk": i}}
            for i in range(chroma_store.CHROMA_BATCH_SIZE + 5)
        ]
        embeddings = [[0.1, 0.2] for _ in chunks]
        with patch.object(chroma_store.collection, "upsert") as mock_upsert:
            stored = chroma_store.store_chunks(
                chunks=chunks,
                embeddings=embeddings,
                document_id="doc-batch",
                source_name="big.pdf",
            )

        self.assertEqual(stored, len(chunks))
        self.assertEqual(mock_upsert.call_count, 2)


if __name__ == "__main__":
    unittest.main()
