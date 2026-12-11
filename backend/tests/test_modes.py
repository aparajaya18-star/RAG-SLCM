from unittest.mock import patch

from app.generation import modes

CHUNK = {
    "text": "A diode lets current flow in one direction. It is used in rectifiers and voltage regulators.",
    "metadata": {"document_id": "d1", "source": "diodes.pdf", "page": 4, "chunk": 0},
}


def turn(**overrides):
    base = dict(
        verdict="start", feedback="", explanation="", answer="rectifiers and regulators",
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
        ":::hint\nThink about which way the junction opposes flow.\n:::\n\n"
        ":::meta\nmisses=0\n:::"
    )
    assert result["sources"][0]["page"] == 4 and result["sources"][0]["id"] == "S1"
    assert result["sources"][0]["excerpt"] == "lets current flow in one direction"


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


def test_socratic_revealed_teaches_with_the_explanation():
    result, _ = run_socratic([turn(
        verdict="revealed", feedback="Okay.", explanation="A diode blocks reverse current because of its junction.",
        answer="junction capacitance")], question="I'm not sure")
    assert result["answer"].startswith("A diode blocks reverse current because of its junction.\n\n**")
    assert not result["answer"].startswith("Okay.")


def test_socratic_second_wrong_answer_in_a_row_is_taught():
    history = [
        {"role": "user", "content": "Explain diodes"},
        {"role": "assistant", "content": "**Q?**\n\n:::hint\nh\n:::\n\n:::meta\nmisses=1\n:::"},
    ]
    result, prompts = run_socratic(
        [turn(verdict="incorrect", feedback="Not quite.", explanation="It discards the datagram silently.")],
        history, "it sends a message")
    assert "Wrong answers in a row so far: 1" in prompts[0]
    assert result["answer"].startswith("It discards the datagram silently.")
    assert "misses=0" in result["answer"]


def test_socratic_first_wrong_answer_counts_a_miss_without_revealing():
    result, _ = run_socratic([turn(verdict="incorrect", feedback="Not quite.", explanation="Secret teaching.")], [
        {"role": "user", "content": "Explain diodes"},
        {"role": "assistant", "content": "**Q?**\n\n:::meta\nmisses=0\n:::"},
    ], "no idea what")
    assert result["answer"].startswith("Not quite.")
    assert "Secret teaching" not in result["answer"]
    assert "misses=1" in result["answer"]


def test_socratic_correct_answer_resets_misses():
    result, _ = run_socratic([turn(verdict="correct", feedback="Yes.")], [
        {"role": "assistant", "content": "**Q?**\n\n:::meta\nmisses=1\n:::"},
    ], "right answer")
    assert "misses=0" in result["answer"]


def test_socratic_loose_quote_still_matches_the_passage():
    result, _ = run_socratic([turn(quote="A DIODE lets current flow, in one direction!")])
    assert not result.get("insufficient")
    assert result["sources"][0]["excerpt"] == "A DIODE lets current flow, in one direction!"


def test_socratic_wrong_quote_never_blocks_the_turn():
    result, _ = run_socratic([turn(quote="words that are nowhere", source=9)])
    assert not result.get("insufficient")
    assert result["sources"][0]["id"] == "S1"
    assert result["sources"][0]["excerpt"].startswith("A diode lets current")


def test_socratic_prompt_sees_previous_question_and_student_answer_without_old_hint():
    history = [
        {"role": "user", "content": "Explain diodes"},
        {"role": "assistant", "content": "**Why do diodes block reverse current?**\n\n:::hint\nSECRET HINT TEXT\n:::\n\n:::meta\nmisses=0\n:::"},
    ]
    _, prompts = run_socratic([turn(verdict="partial")], history, "because of the junction")
    assert "Why do diodes block reverse current?" in prompts[0]
    assert "because of the junction" in prompts[0]
    assert "SECRET HINT TEXT" not in prompts[0]
    assert "misses=" not in prompts[0].split("Wrong answers in a row")[0]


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
