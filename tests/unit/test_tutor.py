import json
import shutil
from pathlib import Path

from paperlab.tutor import (
    continue_tutor,
    current_question,
    list_tutor_sessions,
    load_tutor,
    run_prediction,
    skill_map,
    start_prediction_lab,
    start_tutor,
    submit_answer,
    submit_assessment,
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
        "multihead-width-16",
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
    submit_answer(ROOT, SLUG, session_id, "512", 5)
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


def test_tutor_can_complete_every_reviewed_question() -> None:
    session = start_tutor(ROOT, SLUG)
    session_id = session["session_id"]

    for _ in range(50):
        content, session = load_tutor(ROOT, SLUG, session_id)
        if session["view"] == "complete":
            break
        if session["view"] == "diagnostic_map":
            continue_tutor(ROOT, SLUG, session_id)
            continue
        if session["view"] == "assessment":
            submit_assessment(ROOT, SLUG, session_id, "correct")
            continue
        if session["view"] == "feedback":
            continue_tutor(ROOT, SLUG, session_id)
            continue
        if session["view"] == "experiment_ready":
            run_prediction(ROOT, SLUG, session_id)
            continue
        if session["view"] == "experiment_result":
            continue_tutor(ROOT, SLUG, session_id)
            continue

        question = current_question(content, session)
        assert question is not None
        mode = question.check["mode"]
        answer = (
            str(question.check["expected"])
            if mode in {"exact", "numeric_tolerance"}
            else "Reviewed explanation"
        )
        submit_answer(ROOT, SLUG, session_id, answer, 4)
    else:
        raise AssertionError("tutor did not complete within its bounded transition count")

    assert session["stage"] == "complete"
    assert len(session["responses"]) == len(session["question_order"]) == 12
    assert len(session["question_order"]) < len(content.questions)


def test_prediction_lab_locks_answer_until_exact_code_runs() -> None:
    session = start_prediction_lab(ROOT, SLUG)
    session_id = session["session_id"]

    assert session["question_order"] == ["storage-code-13", "storage-prediction-14"]
    submit_answer(ROOT, SLUG, session_id, "B", 4)
    continue_tutor(ROOT, SLUG, session_id)
    _, session = submit_answer(ROOT, SLUG, session_id, "4", 5)

    response = session["responses"][-1]
    assert session["view"] == "experiment_ready"
    assert response["revealed"] is False
    assert "reviewed_answer" not in response

    _, session = run_prediction(ROOT, SLUG, session_id)
    response = session["responses"][-1]
    assert session["view"] == "experiment_result"
    assert response["objective_passed"] is True
    assert response["experiment"]["runs"] == [
        {"tokens": 128, "entries": 16_384, "bytes": 65_536},
        {"tokens": 256, "entries": 65_536, "bytes": 262_144},
    ]
    assert response["experiment"]["byte_ratio"] == 4.0


def test_web_answer_is_resumable_and_appended_to_history(tmp_path: Path) -> None:
    pack = tmp_path / "papers" / SLUG
    pack.parent.mkdir()
    shutil.copytree(ROOT / "papers" / SLUG, pack)
    created = start_prediction_lab(tmp_path, SLUG, surface="web")

    submit_answer(tmp_path, SLUG, created["session_id"], "B", 5)

    _, restarted_session = load_tutor(tmp_path, SLUG, created["session_id"])
    assert restarted_session["responses"][0]["attempts"][0]["answer"] == "B"
    assert list_tutor_sessions(tmp_path, SLUG)[0]["session_id"] == created["session_id"]
    history_path = tmp_path / ".paperlab" / "history" / f"{SLUG}.jsonl"
    events = [json.loads(line) for line in history_path.read_text().splitlines()]
    assert events == [
        {
            "answer": "B",
            "attempt": 1,
            "confidence": 5,
            "event": "answer_submitted",
            "mode": "prediction_lab",
            "paper_slug": SLUG,
            "question_id": "storage-code-13",
            "recorded_at": events[0]["recorded_at"],
            "schema_version": 1,
            "session_id": created["session_id"],
            "source_version": "arXiv:1706.03762v7",
        }
    ]


def test_new_web_quiz_rotates_away_from_seen_diagnostic(tmp_path: Path) -> None:
    pack = tmp_path / "papers" / SLUG
    pack.parent.mkdir()
    shutil.copytree(ROOT / "papers" / SLUG, pack)
    first = start_tutor(tmp_path, SLUG, surface="web")
    first_question = first["question_order"][0]
    submit_answer(tmp_path, SLUG, first["session_id"], "B", 5)

    second = start_tutor(tmp_path, SLUG, surface="web")

    assert first_question == "architecture-02"
    assert second["question_order"][0] == "motivation-01"
    assert len(second["question_order"]) == 12
    assert second["question_bank_size"] == 25
