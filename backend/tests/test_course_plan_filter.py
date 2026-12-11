from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main
from app.generation import answer_generator, core, practice
from app.ingestion.plan import plan_lines


def sample_pages():
    bodies = [
        "Course Plan\nCourse Code: CSS 2103\nUnit 1: Data cleaning and\npreparation\nModule 2: Regression",
        "Unit 3: Clustering\nalgorithms\n12\nReferences",
        "Unit 4: Time series\nPage 3 of 4",
        "Credits: 4\nUnit 5: Visualisation",
    ]
    return [
        f"Dept of CSE Manipal University\nCSS 2103 Syllabus - {n}\n{body}\n{n}\nwww.example.edu"
        for n, body in enumerate(bodies, start=1)
    ]


def test_plan_lines_keeps_topics_only():
    assert plan_lines(sample_pages()) == [
        "Unit 1: Data cleaning and preparation",
        "Module 2: Regression",
        "Unit 3: Clustering algorithms",
        "Unit 4: Time series",
        "Unit 5: Visualisation",
    ]


def test_plan_lines_drops_page_numbers_and_short_pages_keep_headers():
    pages = ["Syllabus\n1\nii\nPage 4\n- 5 -\n6 / 10\nCivil engineering basics\nMix design"]
    assert plan_lines(pages) == ["Civil engineering basics", "Mix design"]


def test_upload_endpoint_returns_filtered_lines(tmp_path):
    client = TestClient(main.app)
    subject = client.post("/subjects", json={"name": "Data"}).json()["subject_id"]
    pages = [{"page": n, "text": text} for n, text in enumerate(sample_pages(), start=1)]

    with patch.object(main, "UPLOAD_DIR", tmp_path), patch.object(main, "load_pdf", return_value=pages):
        response = client.put(
            f"/course-plans/{subject}",
            files={"file": ("plan.pdf", b"%PDF-1.4 stub", "application/pdf")}
        )

    assert response.status_code == 200
    assert response.json()["lines"][0] == "Unit 1: Data cleaning and preparation"
    assert len(response.json()["lines"]) == 5


def test_math_rule_reaches_prompts():
    assert "LaTeX" in core.MATH_RULE
    seen = []

    def capture(prompt, *args, **kwargs):
        seen.append(prompt)
        raise RuntimeError("stop")

    chunks = [{"text": "Efficiency is eta.", "metadata": {"document_id": "d", "source": "a.pdf", "page": 1, "chunk": 0}}]
    for call in (
        lambda: answer_generator.generate_answer("What is eta?", chunks),
        lambda: practice.generate_mcqs(chunks, 2, "Medium", None),
        lambda: practice.generate_flashcards(chunks, 2, "Medium", None),
        lambda: practice.generate_revision_sheet(chunks, None),
    ):
        with patch.object(answer_generator, "generate_text", side_effect=capture), \
             patch.object(practice, "generate_structured", side_effect=capture):
            try:
                call()
            except RuntimeError:
                pass

    assert len(seen) == 4
    assert all(core.MATH_RULE in prompt for prompt in seen)
