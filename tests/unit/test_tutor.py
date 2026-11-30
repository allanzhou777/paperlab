from pathlib import Path

from paperlab.tutor import (
    continue_tutor,
    current_question,
    load_tutor,
    skill_map,
    start_tutor,
    submit_answer,
)

ROOT = Path(__file__).resolve().parents[2]
SLUG = "transformer-attention"


def test_tutor_starts_with_three_cross_skill_diagnostic_questions() -> None:
    session = start_tutor(ROOT, SLUG)
    content, loaded = load_tutor(ROOT, SLUG, session["session_id"])

    assert loaded["stage"] == "diagnostic"
    assert loaded["diagnostic_count"] == 3
    assert loaded["question_order"][:3] == [
        "architecture-02",
        "equation-04",
        "scaling-05",
    ]
    assert current_question(content, loaded).id == "architecture-02"


def test_tutor_withholds_objective_answer_and_asks_narrower_retry() -> None:
    session = start_tutor(ROOT, SLUG)
    session_id = session["session_id"]

    _, session = submit_answer(ROOT, SLUG, session_id, "A", 4)

    response = session["responses"][-1]
    assert session["view"] == "retry"
    assert response["revealed"] is False
    assert "what rules out your first choice" in response["probe"]

    _, session = submit_answer(ROOT, SLUG, session_id, "B", 4)
    assert session["view"] == "feedback"
    assert session["responses"][-1]["objective_passed"] is True
    assert session["responses"][-1]["revealed"] is True


def test_tutor_stops_after_diagnostic_and_shows_strict_progress_map() -> None:
    session = start_tutor(ROOT, SLUG)
    session_id = session["session_id"]

    submit_answer(ROOT, SLUG, session_id, "Sequential hidden states limit parallel work.", 4)
    submit_answer(ROOT, SLUG, session_id, "B", 4)
    continue_tutor(ROOT, SLUG, session_id)
    submit_answer(ROOT, SLUG, session_id, "C", 5)
    continue_tutor(ROOT, SLUG, session_id)
    submit_answer(ROOT, SLUG, session_id, "8", 5)
    content, session = continue_tutor(ROOT, SLUG, session_id)

    assert session["view"] == "diagnostic_map"
    levels = {item["name"]: item["level"] for item in skill_map(content, session)}
    assert levels["foundations"] == 3
    assert levels["mechanism"] == 3
    assert levels["calculation"] == 3
    assert levels["prediction"] == 0

    _, session = continue_tutor(ROOT, SLUG, session_id)
    assert session["stage"] == "learning"
    assert session["view"] == "question"
