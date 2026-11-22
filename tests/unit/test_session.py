from pathlib import Path

import pytest

from paperlab.content import Question
from paperlab.errors import PaperLabError
from paperlab.session import SessionStore, record_answer, reveal_answer, transition


def test_answer_is_persisted_before_feedback_is_revealed(tmp_path: Path) -> None:
    store = SessionStore(tmp_path, "paper")
    session = store.create("paper-id", "v1")
    session["question_ids"] = ["q1"]
    transition(session, "ORIENTATION", "ACTIVE_RECALL")
    response = record_answer(session, _question(), "my answer", 3)
    store.save(session)

    persisted = store.load(session["session_id"])
    assert persisted["responses"][0]["answer"] == "my answer"
    assert persisted["responses"][0]["revealed"] is False
    assert persisted["responses"][0]["reviewed_answer"] is None

    reveal_answer(
        response,
        _question(),
        objective_passed=None,
        self_assessment="partial",
    )
    store.save(session)
    reviewed = store.load(session["session_id"])["responses"][0]
    assert reviewed["revealed"] is True
    assert reviewed["reviewed_answer"] == "reviewed"
    assert reviewed["self_assessment"] == "partial"


def test_invalid_state_transition_is_rejected(tmp_path: Path) -> None:
    session = SessionStore(tmp_path, "paper").create("paper-id", "v1")

    with pytest.raises(PaperLabError) as caught:
        transition(session, "ORIENTATION", "RUNNING")

    assert caught.value.reason_code == "SESSION_STATE_INVALID"


def test_review_session_uses_short_state_path(tmp_path: Path) -> None:
    session = SessionStore(tmp_path, "paper").create("paper-id", "v1", review_mode=True)
    assert session["state"] == "REVIEW_RECALL"
    transition(session, "REVIEW_RECALL", "COMPLETE")
    assert session["state"] == "COMPLETE"


def _question() -> Question:
    return Question(
        id="q1",
        phase="mechanism",
        objective="test delayed reveal",
        prompt="question",
        answer_type="recall_short",
        reviewed_answer="reviewed",
        why_it_matters="reason",
        source={"url": "https://example.invalid", "section": "1", "locator": "x"},
        check={"mode": "self_review"},
    )
