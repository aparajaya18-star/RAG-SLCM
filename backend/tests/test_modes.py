from unittest.mock import patch

from app.generation import modes

CHUNK = {
    "text": "A diode lets current flow in one direction. It is used in rectifiers and voltage regulators.",
    "metadata": {"document_id": "d1", "source": "diodes.pdf", "page": 4, "chunk": 0},
}


def turn(**overrides):
    base = dict(
        verdict="start", feedback="", answer="rectifiers and regulators",
        question="What happens to current through a diode in reverse?",
        hint="Think about which way the junction opposes flow.",
        source=1, quote="lets current flow in one direction",
    )
    base.update(overrides)
    return modes.SocraticTurn(**base)


def run_socratic(turns, history=None, question="Explain diodes"):
    prompts = []
    queue = list(turns)

    def fake(prompt, schema, **kwargs):
        prompts.append(prompt)
        return queue.pop(0)

    with patch.object(modes, "retrieve_chunks", return_value=[CHUNK]), \
         patch.object(modes, "generate_structured", side_effect=fake):
        return modes.socratic(question, ["d1"], "Beginner", history or []), prompts


def test_socratic_start_has_question_hint_and_source():
    result, _ = run_socratic([turn()])
    assert result["answer"] == (
        "**What happens to current through a diode in reverse?**\n\n"
        ":::hint\nThink about which way the junction opposes flow.\n:::"
    )
    assert result["sources"][0]["page"] == 4 and result["sources"][0]["id"] == "S1"


def test_socratic_feedback_comes_before_the_question():
    result, _ = run_socratic([turn(verdict="correct", feedback="Yes, it blocks current.")])
    assert result["answer"].startswith("Yes, it blocks current.\n\n**What happens")


def test_socratic_hint_that_leaks_the_answer_is_replaced():
    result, _ = run_socratic([turn(hint="It is used in rectifiers and regulators.")])
    assert modes.FALLBACK_HINT in result["answer"]
    assert "rectifiers" not in result["answer"]


def test_socratic_feedback_that_leaks_is_dropped_for_wrong_answers():
    result, _ = run_socratic([turn(verdict="incorrect", feedback="No, they are rectifiers and regulators.")])
    assert result["answer"].startswith("Not quite.\n\n**")
    assert "rectifiers" not in result["answer"]


def test_socratic_revealed_keeps_its_explanation():
    result, _ = run_socratic([turn(verdict="revealed", feedback="It blocks current in reverse.", answer="junction capacitance")])
    assert result["answer"].startswith("It blocks current in reverse.")


def test_socratic_retries_an_invented_quote_once():
    result, prompts = run_socratic([turn(quote="made up"), turn()])
    assert len(prompts) == 2 and not result.get("insufficient")


def test_socratic_gives_up_after_two_invented_quotes():
    result, _ = run_socratic([turn(quote="made up"), turn(quote="also made up")])
    assert result["insufficient"] is True and result["sources"] == []


def test_socratic_prompt_sees_previous_question_and_student_answer_without_old_hint():
    history = [
        {"role": "user", "content": "Explain diodes"},
        {"role": "assistant", "content": "**Why do diodes block reverse current?**\n\n:::hint\nSECRET HINT TEXT\n:::"},
    ]
    _, prompts = run_socratic([turn(verdict="partial")], history, "because of the junction")
    assert "Why do diodes block reverse current?" in prompts[0]
    assert "because of the junction" in prompts[0]
    assert "SECRET HINT TEXT" not in prompts[0]


def test_socratic_without_passages_is_insufficient():
    with patch.object(modes, "retrieve_chunks", return_value=[]):
        assert modes.socratic("x", ["d1"], "Beginner", [])["insufficient"] is True


def test_tutor_prompt_and_result():
    seen = []

    def fake(prompt, **kwargs):
        seen.append(prompt)
        return "Plain summary [S1]\n\n:::answer\nOne direction.\n:::"

    with patch.object(modes, "retrieve_chunks", return_value=[CHUNK]), patch.object(modes, "generate_text", side_effect=fake):
        result = modes.tutor("What is a diode?", ["d1"], "Beginner", [])

    assert result["answer"].startswith("Plain summary")
    assert result["sources"][0]["filename"] == "diodes.pdf"
    prompt = seen[0]
    assert "Beginner level" in prompt and "Worked example" in prompt and "Try it yourself" in prompt
    assert "What is a diode?" in prompt and modes.MATH_RULE in prompt


def test_tutor_without_passages_is_insufficient():
    with patch.object(modes, "retrieve_chunks", return_value=[]):
        assert modes.tutor("x", ["d1"], "Beginner", [])["insufficient"] is True
