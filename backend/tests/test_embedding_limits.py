from datetime import datetime, timezone
from uuid import UUID
from unittest.mock import patch

import pymupdf
import pytest
from fastapi.testclient import TestClient
from google.genai import errors as genai_errors

from app import main
from app.embeddings import embedder, limits
from app.ingestion.chunker import split_pages


class Clock:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def make_pacer(rpm=10, tpm=1000):
    clock = Clock()
    return limits.Pacer(rpm, tpm, clock=clock.time, sleep=clock.sleep), clock


def test_pacer_waits_for_the_window_instead_of_failing():
    pacer, clock = make_pacer()
    pacer.wait(5, 10)
    pacer.wait(5, 10)
    assert clock.slept == []
    pacer.wait(5, 10)
    assert len(clock.slept) == 1 and 59 <= clock.slept[0] <= 61


def test_pacer_also_respects_the_token_limit():
    pacer, clock = make_pacer(rpm=100, tpm=1000)
    pacer.wait(2, 800)
    pacer.wait(2, 300)
    assert clock.slept and clock.slept[0] > 50


def test_pacer_lets_an_oversized_batch_through_when_idle():
    pacer, clock = make_pacer(rpm=10, tpm=100)
    pacer.wait(50, 5000)
    assert clock.slept == []


def test_pacer_cool_down_delays_the_next_request():
    pacer, clock = make_pacer()
    pacer.cool_down(20)
    pacer.wait(1, 1)
    assert clock.slept and clock.slept[0] >= 19


def test_estimate_seconds_uses_the_slower_limit():
    texts = ["x" * 3500] * 60
    assert limits.estimate_seconds(texts, rpm=100, tpm=30000) == 120
    assert limits.estimate_seconds(["short"] * 50, rpm=50, tpm=30000) == 60


def budget_at(tmp_path, hour, limit=100, day=11):
    moment = datetime(2026, 12, day, hour, 0, tzinfo=timezone.utc)
    return limits.DailyBudget(tmp_path / "b.json", limit=limit, clock=lambda: moment)


def test_budget_reserves_releases_and_refuses(tmp_path):
    budget = budget_at(tmp_path, 12)
    budget.reserve(60)
    with pytest.raises(limits.EmbeddingLimit) as error:
        budget.reserve(50)
    assert "40 are left" in str(error.value) and "needs 50" in str(error.value)
    budget.release(30)
    budget.reserve(50)
    assert budget.read() == 80


def test_budget_resets_at_midnight_pacific(tmp_path):
    before = budget_at(tmp_path, 7)
    before.reserve(90)
    assert budget_at(tmp_path, 7).read() == 90
    assert budget_at(tmp_path, 8).read() == 0


def api_error(code, text):
    return genai_errors.APIError(code, {"error": {"message": text}})


class FakeResponse:
    def __init__(self, count):
        self.embeddings = [type("E", (), {"values": [0.1, 0.2]})() for _ in range(count)]


@pytest.fixture
def quiet_pacer():
    pacer, clock = make_pacer(rpm=1000, tpm=10**9)
    with patch.object(embedder, "pacer", pacer), patch.object(embedder.time, "sleep") as sleep:
        yield sleep


def test_daily_limit_is_not_retried(quiet_pacer):
    error = api_error(429, "Quota exceeded: embed_content_free_tier_requests PerDay limit: 1000")
    with patch.object(embedder.client.models, "embed_content", side_effect=error) as call:
        with pytest.raises(limits.EmbeddingLimit):
            embedder.embed_texts(["a", "b"])
    assert call.call_count == 1
    quiet_pacer.assert_not_called()


def test_minute_limit_is_waited_out_then_succeeds(quiet_pacer):
    error = api_error(429, "Quota exceeded: PerMinute")
    with patch.object(embedder.client.models, "embed_content", side_effect=[error, error, FakeResponse(2)]):
        vectors = embedder.embed_texts(["a", "b"])
    assert len(vectors) == 2
    assert [call.args[0] for call in quiet_pacer.call_args_list] == list(embedder.RETRY_DELAYS[:2])


def test_gives_up_after_the_last_delay(quiet_pacer):
    error = api_error(429, "Quota exceeded: PerMinute")
    with patch.object(embedder.client.models, "embed_content", side_effect=error) as call:
        with pytest.raises(genai_errors.APIError):
            embedder.embed_texts(["a", "b"])
    assert call.call_count == len(embedder.RETRY_DELAYS) + 1


def test_progress_is_reported_per_batch(quiet_pacer):
    seen = []
    texts = [f"t{i}" for i in range(45)]
    with patch.object(embedder.client.models, "embed_content", side_effect=lambda **kw: FakeResponse(len(kw["contents"]))):
        embedder.embed_texts(texts, progress=lambda done, total: seen.append((done, total)))
    assert seen == [(20, 45), (40, 45), (45, 45)]


def page(number, text):
    return {"page": number, "text": text}


def test_short_slides_are_packed_and_cite_their_first_page():
    pages = [page(n, f"Slide {n} covers the unique idea {n * 13} with a short explanation attached.") for n in range(1, 10)]
    chunks = split_pages(pages)
    assert [c["metadata"]["page"] for c in chunks] == [1, 4, 7]
    assert all("Slide" in c["text"] for c in chunks)


def test_repeated_footers_and_page_numbers_are_removed():
    topics = ["queues", "stacks", "trees", "graphs", "hashing", "sorting", "heaps", "tries"]
    pages = [page(n, f"Today we study {topics[n - 1]} and how they behave.\nDept of CSE, Spring term\n{n}") for n in range(1, 9)]
    text = " ".join(c["text"] for c in split_pages(pages))
    assert "Dept of CSE" not in text and "study hashing" in text


def test_identical_chunks_and_tiny_fragments_are_dropped():
    long = "A" * 900
    pages = [page(1, long), page(5, long), page(9, "ok")]
    chunks = split_pages(pages)
    assert len(chunks) == 1 and chunks[0]["metadata"]["page"] == 1


def test_a_tiny_single_page_document_still_produces_a_chunk():
    assert len(split_pages([page(1, "Hi")])) == 1


def test_long_pages_keep_their_overlapping_chunks():
    chunks = split_pages([page(1, " ".join(f"word{i}" for i in range(500)))])
    assert len(chunks) >= 3 and [c["metadata"]["chunk"] for c in chunks] == list(range(len(chunks)))


def pdf_bytes(text="Lecture notes about retrieval."):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def upload(tmp_path):
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    store = lambda **kw: len(kw["chunks"])
    test_budget = limits.DailyBudget(tmp_path / "b.json", limit=50)
    with patch.object(main, "UPLOAD_DIR", uploads), patch.object(main, "store_chunks", side_effect=store), \
         patch.object(main, "budget", test_budget):
        client = TestClient(main.app)

        def send(**kwargs):
            return client.post("/documents/upload", files={"file": ("n.pdf", pdf_bytes(), "application/pdf")}, **kwargs)

        yield send, uploads, test_budget


def test_upload_reports_progress_and_keeps_the_budget_spent(upload):
    send, uploads, budget = upload
    seen = []
    job = "00000000-0000-0000-0000-000000000001"

    def fake_embed(texts, progress=None):
        progress(len(texts), len(texts))
        seen.append(main.stages.get(UUID(job)))
        return [[0.1]] * len(texts)

    with patch.object(main, "embed_texts", side_effect=fake_embed):
        response = send(params={"job": job})
    assert response.status_code == 200 and seen == ["Indexing passages 1/1"]
    assert budget.read() == 1


def test_upload_too_big_to_index_is_refused_before_spending_anything(upload):
    send, uploads, budget = upload
    with patch.object(main, "estimate_seconds", return_value=900), patch.object(main, "embed_texts") as embed:
        response = send()
    assert response.status_code == 413 and "Split it" in response.json()["detail"]
    embed.assert_not_called()
    assert budget.read() == 0 and list(uploads.iterdir()) == []


def test_upload_over_the_daily_budget_says_so(upload):
    send, uploads, budget = upload
    budget.reserve(50)
    with patch.object(main, "embed_texts") as embed:
        response = send()
    assert response.status_code == 503 and "midnight Pacific" in response.json()["detail"]
    embed.assert_not_called()
    assert list(uploads.iterdir()) == []


def test_failed_embedding_gives_the_unspent_budget_back(upload):
    send, uploads, budget = upload

    def fail(texts, progress=None):
        raise RuntimeError("boom")

    with patch.object(main, "embed_texts", side_effect=fail):
        response = send()
    assert response.status_code == 500
    assert budget.read() == 0 and list(uploads.iterdir()) == []


def test_busy_upload_message_does_not_mention_daily_messages(upload):
    send, uploads, budget = upload
    with patch.object(main, "embed_texts", side_effect=api_error(503, "overloaded")):
        response = send()
    assert response.status_code == 503
    assert "daily messages" not in response.json()["detail"] and "not added" in response.json()["detail"]


def test_boilerplate_removal_never_empties_a_document():
    pages = [page(n, f"Same line on every single page of this deck {n}") for n in range(1, 9)]
    assert split_pages(pages)


def test_every_batch_goes_through_the_pacer(quiet_pacer):
    spy, _ = make_pacer(rpm=1000, tpm=10**9)
    calls = []
    spy.wait = lambda items, tokens: calls.append(items)
    with patch.object(embedder, "pacer", spy), patch.object(
        embedder.client.models, "embed_content", side_effect=lambda **kw: FakeResponse(len(kw["contents"]))
    ):
        embedder.embed_texts([f"t{i}" for i in range(45)])
    assert calls == [20, 20, 5]
