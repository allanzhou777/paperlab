import json
import os
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from .content import Question, StudyContent, check_objective, load_study_content
from .errors import PaperLabError
from .prediction import run_experiment

MAX_ANSWER_CHARACTERS = 4_000
FULL_QUIZ_QUESTION_COUNT = 12
VALID_ASSESSMENTS = {"incorrect", "partial", "correct"}
SKILL_GROUPS = (
    ("foundations", {"orientation"}),
    ("mechanism", {"mechanism", "architecture"}),
    ("calculation", {"derivation"}),
    ("evidence", {"evidence", "limits"}),
    ("prediction", {"prediction"}),
)


class TutorStore:
    def __init__(self, project_root: Path, slug: str) -> None:
        self.directory = project_root / ".paperlab" / "tutor" / slug
        self.directory.mkdir(parents=True, exist_ok=True)
        self.slug = slug

    def create(self, content: StudyContent, *, surface: str = "api") -> dict:
        exposure = self.question_exposure() if surface == "web" else Counter()
        question_order, diagnostic_count = _varied_question_order(content.questions, exposure)
        now = _utc_now()
        session = {
            "schema_version": 1,
            "session_id": uuid.uuid4().hex[:12],
            "paper_slug": self.slug,
            "paper_id": content.paper_id,
            "source_version": content.source_version,
            "surface": surface,
            "mode": "full_quiz",
            "stage": "diagnostic",
            "view": "question",
            "question_order": question_order,
            "diagnostic_count": diagnostic_count,
            "question_bank_size": len(content.questions),
            "position": 0,
            "responses": [],
            "created_at": now,
            "updated_at": now,
        }
        self.save(session)
        return session

    def create_prediction_lab(
        self, content: StudyContent, experiment_id: str, *, surface: str = "api"
    ) -> dict:
        lab_questions = [
            question
            for question in content.questions
            if question.lab and question.lab.get("id") == experiment_id
        ]
        if [question.lab["step"] for question in lab_questions] != ["understand_code", "predict"]:
            raise PaperLabError(
                "CONTENT_INVALID", "prediction lab requires one comprehension and one prediction"
            )
        now = _utc_now()
        session = {
            "schema_version": 1,
            "session_id": uuid.uuid4().hex[:12],
            "paper_slug": self.slug,
            "paper_id": content.paper_id,
            "source_version": content.source_version,
            "surface": surface,
            "mode": "prediction_lab",
            "stage": "prediction_lab",
            "view": "question",
            "question_order": [question.id for question in lab_questions],
            "diagnostic_count": 0,
            "position": 0,
            "responses": [],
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
            raise PaperLabError("TUTOR_SESSION_NOT_FOUND", "tutor session was not found") from error
        if (
            session.get("schema_version") != 1
            or session.get("paper_slug") != self.slug
            or not isinstance(session.get("responses"), list)
        ):
            raise PaperLabError("TUTOR_SESSION_INVALID", "tutor session identity is invalid")
        return session

    def save(self, session: dict) -> None:
        session["updated_at"] = _utc_now()
        path = self.path(session["session_id"])
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(session, indent=2, sort_keys=True) + "\n")
        temporary.replace(path)

    def record_answer_event(
        self, session: dict, question: Question, answer: str, confidence: int, attempt: int
    ) -> None:
        if session.get("surface") != "web":
            return
        history_directory = self.directory.parents[1] / "history"
        history_directory.mkdir(parents=True, exist_ok=True)
        event = {
            "schema_version": 1,
            "event": "answer_submitted",
            "session_id": session["session_id"],
            "paper_slug": self.slug,
            "source_version": session["source_version"],
            "mode": session["mode"],
            "question_id": question.id,
            "attempt": attempt,
            "answer": answer,
            "confidence": confidence,
            "recorded_at": _utc_now(),
        }
        path = history_directory / f"{self.slug}.jsonl"
        with path.open("a") as stream:
            stream.write(json.dumps(event, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def list_web_sessions(self) -> list[dict]:
        sessions = []
        for path in self.directory.glob("*.json"):
            try:
                session = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            if (
                session.get("schema_version") == 1
                and session.get("paper_slug") == self.slug
                and session.get("surface") == "web"
                and isinstance(session.get("responses"), list)
            ):
                sessions.append(session)
        return sorted(sessions, key=lambda item: item.get("updated_at", ""), reverse=True)

    def question_exposure(self) -> Counter[str]:
        exposure: Counter[str] = Counter()
        for session in self.list_web_sessions():
            exposure.update(
                response.get("question_id")
                for response in session["responses"]
                if isinstance(response.get("question_id"), str)
            )
        return exposure

    def path(self, session_id: str) -> Path:
        if len(session_id) != 12 or any(
            character not in "0123456789abcdef" for character in session_id
        ):
            raise PaperLabError("TUTOR_SESSION_NOT_FOUND", "tutor session ID is invalid")
        return self.directory / f"{session_id}.json"


def start_tutor(project_root: Path, slug: str, *, surface: str = "api") -> dict:
    content = load_study_content(project_root, slug)
    return TutorStore(project_root, slug).create(content, surface=surface)


def start_prediction_lab(
    project_root: Path,
    slug: str,
    *,
    experiment_id: str = "attention-score-storage",
    surface: str = "api",
) -> dict:
    content = load_study_content(project_root, slug)
    return TutorStore(project_root, slug).create_prediction_lab(
        content, experiment_id, surface=surface
    )


def list_tutor_sessions(project_root: Path, slug: str) -> list[dict]:
    load_study_content(project_root, slug)
    return TutorStore(project_root, slug).list_web_sessions()


def load_tutor(project_root: Path, slug: str, session_id: str) -> tuple[StudyContent, dict]:
    content = load_study_content(project_root, slug)
    session = TutorStore(project_root, slug).load(session_id)
    if session.get("paper_id") != content.paper_id:
        raise PaperLabError("TUTOR_SESSION_INVALID", "tutor session paper does not match")
    return content, session


def current_question(content: StudyContent, session: dict) -> Question | None:
    position = session.get("position")
    order = session.get("question_order")
    if not isinstance(position, int) or not isinstance(order, list):
        raise PaperLabError("TUTOR_SESSION_INVALID", "tutor question position is invalid")
    if position >= len(order):
        return None
    questions = {question.id: question for question in content.questions}
    try:
        return questions[order[position]]
    except (KeyError, TypeError) as error:
        raise PaperLabError("TUTOR_SESSION_INVALID", "tutor question set is invalid") from error


def submit_answer(
    project_root: Path,
    slug: str,
    session_id: str,
    answer: str,
    confidence: int,
) -> tuple[StudyContent, dict]:
    content, session = load_tutor(project_root, slug, session_id)
    if session.get("view") not in {"question", "retry"}:
        raise PaperLabError("TUTOR_STATE_INVALID", "session is not accepting an answer")
    if not answer.strip() or len(answer) > MAX_ANSWER_CHARACTERS:
        raise PaperLabError("TUTOR_ANSWER_INVALID", "answer must contain 1-4000 characters")
    if confidence not in {1, 2, 3, 4, 5}:
        raise PaperLabError("TUTOR_ANSWER_INVALID", "confidence must be between 1 and 5")
    question = current_question(content, session)
    if question is None:
        raise PaperLabError("TUTOR_STATE_INVALID", "session has no current question")

    response = _current_response(session, question.id)
    attempt_number = len(response["attempts"]) + 1 if response else 1
    store = TutorStore(project_root, slug)
    store.record_answer_event(session, question, answer.strip(), confidence, attempt_number)
    if response is None:
        response = {
            "question_id": question.id,
            "phase": question.phase,
            "attempts": [],
            "revealed": False,
            "objective_passed": None,
            "self_assessment": None,
        }
        session["responses"].append(response)
    response["attempts"].append(
        {"answer": answer.strip(), "confidence": confidence, "answered_at": _utc_now()}
    )
    if question.lab and question.lab.get("step") == "predict":
        session["view"] = "experiment_ready"
        store.save(session)
        return content, session
    objective = check_objective(question, answer)
    if objective is False and len(response["attempts"]) == 1:
        session["view"] = "retry"
        response["probe"] = _probe(question)
    else:
        response["revealed"] = True
        response["reviewed_answer"] = question.reviewed_answer
        response["objective_passed"] = objective
        session["view"] = "assessment" if objective is None else "feedback"
    store.save(session)
    return content, session


def run_prediction(project_root: Path, slug: str, session_id: str) -> tuple[StudyContent, dict]:
    content, session = load_tutor(project_root, slug, session_id)
    if session.get("view") != "experiment_ready":
        raise PaperLabError("TUTOR_STATE_INVALID", "prediction experiment is not ready")
    question = current_question(content, session)
    response = _current_response(session, question.id if question else "")
    if question is None or not question.lab or question.lab.get("step") != "predict":
        raise PaperLabError("TUTOR_STATE_INVALID", "current question has no experiment")
    if response is None or not response.get("attempts"):
        raise PaperLabError("TUTOR_STATE_INVALID", "prediction must be recorded before execution")

    result = run_experiment(project_root, slug, question.lab["id"])
    answer = response["attempts"][-1]["answer"]
    response["experiment"] = result
    response["objective_passed"] = check_objective(question, answer)
    response["reviewed_answer"] = question.reviewed_answer
    response["revealed"] = True
    session["view"] = "experiment_result"
    TutorStore(project_root, slug).save(session)
    return content, session


def submit_assessment(
    project_root: Path,
    slug: str,
    session_id: str,
    assessment: str,
) -> tuple[StudyContent, dict]:
    content, session = load_tutor(project_root, slug, session_id)
    if session.get("view") != "assessment" or assessment not in VALID_ASSESSMENTS:
        raise PaperLabError("TUTOR_STATE_INVALID", "session is not accepting that assessment")
    question = current_question(content, session)
    response = _current_response(session, question.id if question else "")
    if response is None or not response.get("revealed"):
        raise PaperLabError("TUTOR_STATE_INVALID", "current answer has not been reviewed")
    response["self_assessment"] = assessment
    session["view"] = "feedback"
    TutorStore(project_root, slug).save(session)
    return content, session


def continue_tutor(project_root: Path, slug: str, session_id: str) -> tuple[StudyContent, dict]:
    content, session = load_tutor(project_root, slug, session_id)
    if session.get("view") == "diagnostic_map":
        session["stage"] = "learning"
        session["view"] = "question"
    elif session.get("view") in {"feedback", "experiment_result"}:
        session["position"] += 1
        if session["diagnostic_count"] and session["position"] == session["diagnostic_count"]:
            session["view"] = "diagnostic_map"
        elif session["position"] >= len(session["question_order"]):
            session["stage"] = "complete"
            session["view"] = "complete"
        else:
            session["view"] = "question"
    else:
        raise PaperLabError("TUTOR_STATE_INVALID", "session cannot continue from this state")
    TutorStore(project_root, slug).save(session)
    return content, session


def skill_map(content: StudyContent, session: dict) -> list[dict]:
    responses = session.get("responses", [])
    questions_by_id = {question.id: question for question in content.questions}
    result = []
    for name, phases in SKILL_GROUPS:
        group_responses = [
            response
            for response in responses
            if questions_by_id.get(response.get("question_id"), None)
            and questions_by_id[response["question_id"]].phase in phases
        ]
        group_questions = [question for question in content.questions if question.phase in phases]
        attempts = len(group_responses)
        reviewed = sum(bool(response.get("revealed")) for response in group_responses)
        successes = sum(_successful(response) for response in group_responses)
        failures = sum(_failed(response) for response in group_responses)
        if attempts == 0:
            level = 0
        elif reviewed == 0:
            level = 1
        elif successes == 0:
            level = 2
        elif successes == 1:
            level = 3
        else:
            level = 4
        if (
            successes >= 2
            and failures == 0
            and reviewed == len(group_questions)
            and any(question.answer_type == "prediction" for question in group_questions)
        ):
            level = 5
        result.append(
            {
                "name": name,
                "level": level,
                "attempted": attempts,
                "question_count": len(group_questions),
            }
        )
    return result


def _varied_question_order(
    questions: tuple[Question, ...], exposure: Counter[str]
) -> tuple[list[str], int]:
    indexed = {question.id: index for index, question in enumerate(questions)}
    diagnostic_ids = _diagnostic_ids(questions, exposure, indexed)
    eligible = [
        question
        for question in questions
        if question.id not in diagnostic_ids and question.lab is None
    ]
    selected = list(diagnostic_ids)
    phase_counts = Counter(
        question.phase for question in questions if question.id in diagnostic_ids
    )
    target = min(FULL_QUIZ_QUESTION_COUNT, len(eligible) + len(selected))
    while len(selected) < target and eligible:
        question = min(
            eligible,
            key=lambda item: (
                exposure[item.id],
                phase_counts[item.phase],
                indexed[item.id],
            ),
        )
        eligible.remove(question)
        selected.append(question.id)
        phase_counts[question.phase] += 1

    selected_questions = [question for question in questions if question.id in selected]
    if not any(question.answer_type == "prediction" for question in selected_questions):
        predictions = [
            question
            for question in questions
            if question.answer_type == "prediction" and question.lab is None
        ]
        if predictions:
            prediction = min(predictions, key=lambda item: (exposure[item.id], indexed[item.id]))
            selected[-1] = prediction.id
    return selected, len(diagnostic_ids)


def _diagnostic_ids(
    questions: tuple[Question, ...], exposure: Counter[str], indexed: dict[str, int]
) -> list[str]:
    selected = []
    for _, phases in SKILL_GROUPS:
        candidates = [
            question
            for question in questions
            if question.phase in phases and question.answer_type != "prediction"
        ]
        if candidates:
            selected.append(
                min(
                    candidates,
                    key=lambda item: (
                        exposure[item.id],
                        item.check.get("mode") not in {"exact", "numeric_tolerance"},
                        indexed[item.id],
                    ),
                ).id
            )
        if len(selected) == 3:
            break
    if len(selected) < 3:
        raise PaperLabError("CONTENT_INVALID", "tutor mode requires three diagnostic questions")
    return selected


def _current_response(session: dict, question_id: str) -> dict | None:
    return next(
        (
            response
            for response in reversed(session["responses"])
            if response["question_id"] == question_id
        ),
        None,
    )


def _probe(question: Question) -> str:
    if question.answer_type == "numeric":
        return "Which equation or intermediate value determines this number? Recalculate it before trying again."
    if question.answer_type == "multiple_choice":
        return "Which option is consistent with the mechanism in the cited section, and what rules out your first choice?"
    return "What specific claim from the cited section supports your answer? State the causal step, not only the conclusion."


def _successful(response: dict) -> int:
    return int(
        response.get("objective_passed") is True or response.get("self_assessment") == "correct"
    )


def _failed(response: dict) -> int:
    return int(
        len(response.get("attempts", [])) > 1
        or response.get("objective_passed") is False
        or response.get("self_assessment") in {"incorrect", "partial"}
    )


def _utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")
