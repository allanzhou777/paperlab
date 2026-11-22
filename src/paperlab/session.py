import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from .content import Question
from .errors import PaperLabError

TRANSITIONS = {
    "ORIENTATION": "ACTIVE_RECALL",
    "ACTIVE_RECALL": "PREDICTION",
    "PREDICTION": "CONTRACT_REVIEW",
    "CONTRACT_REVIEW": "APPROVED",
    "APPROVED": "RUNNING",
    "RUNNING": "RESULT_REVIEW",
    "RESULT_REVIEW": "REFLECTION",
    "REFLECTION": "COMPLETE",
    "REVIEW_RECALL": "COMPLETE",
}


class SessionStore:
    def __init__(self, project_root: Path, slug: str) -> None:
        self.directory = project_root / ".paperlab" / "sessions" / slug
        self.directory.mkdir(parents=True, exist_ok=True)
        self.slug = slug

    def create(self, paper_id: str, source_version: str, *, review_mode: bool = False) -> dict:
        now = utc_now()
        session = {
            "schema_version": 1,
            "session_id": uuid.uuid4().hex[:12],
            "paper_slug": self.slug,
            "paper_id": paper_id,
            "source_version": source_version,
            "state": "REVIEW_RECALL" if review_mode else "ORIENTATION",
            "review_mode": review_mode,
            "question_index": 0,
            "responses": [],
            "approval": None,
            "receipt_json": None,
            "challenge_receipt_json": None,
            "reflection": None,
            "misconception": None,
            "created_at": now,
            "updated_at": now,
        }
        self.save(session)
        return session

    def load(self, session_id: str) -> dict:
        path = self.path(session_id)
        try:
            session = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as error:
            raise PaperLabError("SESSION_NOT_FOUND", f"cannot load session {session_id}") from error
        if session.get("paper_slug") != self.slug or session.get("schema_version") != 1:
            raise PaperLabError("SESSION_STATE_INVALID", "session identity is invalid")
        return session

    def save(self, session: dict) -> None:
        session["updated_at"] = utc_now()
        path = self.path(session["session_id"])
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(session, indent=2, sort_keys=True) + "\n")
        temporary.replace(path)

    def path(self, session_id: str) -> Path:
        if not session_id or any(character not in "0123456789abcdef" for character in session_id):
            raise PaperLabError("SESSION_NOT_FOUND", "session ID is invalid")
        return self.directory / f"{session_id}.json"

    def list_sessions(self) -> list[dict]:
        sessions = []
        for path in sorted(self.directory.glob("*.json")):
            try:
                sessions.append(json.loads(path.read_text()))
            except (OSError, json.JSONDecodeError):
                continue
        return sessions


def transition(session: dict, expected: str, destination: str) -> None:
    if session.get("state") != expected or TRANSITIONS.get(expected) != destination:
        raise PaperLabError(
            "SESSION_STATE_INVALID",
            f"cannot transition from {session.get('state')} using {expected} -> {destination}",
        )
    session["state"] = destination


def record_answer(session: dict, question: Question, answer: str, confidence: int) -> dict:
    if session.get("state") not in {"ACTIVE_RECALL", "REVIEW_RECALL"}:
        raise PaperLabError("SESSION_STATE_INVALID", "answers require a recall state")
    if not 1 <= confidence <= 5:
        raise PaperLabError("SESSION_STATE_INVALID", "confidence must be between 1 and 5")
    response = {
        "question_id": question.id,
        "answer": answer,
        "confidence": confidence,
        "answered_at": utc_now(),
        "revealed": False,
        "reviewed_answer": None,
        "objective_passed": None,
        "self_assessment": None,
    }
    session["responses"].append(response)
    session["question_index"] += 1
    return response


def reveal_answer(
    response: dict,
    question: Question,
    *,
    objective_passed: bool | None,
    self_assessment: str | None,
) -> None:
    if response.get("revealed"):
        raise PaperLabError("SESSION_STATE_INVALID", "answer has already been revealed")
    if self_assessment not in {None, "incorrect", "partial", "correct"}:
        raise PaperLabError("SESSION_STATE_INVALID", "invalid self-assessment")
    response["revealed"] = True
    response["reviewed_answer"] = question.reviewed_answer
    response["objective_passed"] = objective_passed
    response["self_assessment"] = self_assessment
    response["reviewed_at"] = utc_now()


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")
