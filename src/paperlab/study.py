import tomllib
from pathlib import Path

from .content import Question, check_objective, load_replay, load_study_content
from .errors import PaperLabError
from .review import ReviewQueue
from .session import SessionStore, record_answer, reveal_answer, transition, utc_now
from .workflow import execute_run


def run_study(
    project_root: Path,
    slug: str,
    *,
    resume_id: str | None = None,
    replay_path: Path | None = None,
    export_path: Path | None = None,
    review_due: bool = False,
) -> int:
    content = load_study_content(project_root, slug)
    questions_by_id = {question.id: question for question in content.questions}
    queue = ReviewQueue(project_root, slug)
    replay = load_replay(replay_path, slug) if replay_path else None
    io = _StudyIO(replay)
    store = SessionStore(project_root, slug)

    if resume_id:
        session = store.load(resume_id)
    else:
        selected = tuple(question for question in content.questions if question.lab is None)
        if replay and replay.get("question_ids"):
            requested = replay["question_ids"]
            if not isinstance(requested, list) or len(requested) != len(set(requested)):
                raise PaperLabError("CONTENT_INVALID", "replay question_ids must be a unique list")
            try:
                selected = tuple(questions_by_id[question_id] for question_id in requested)
            except (KeyError, TypeError) as error:
                raise PaperLabError(
                    "CONTENT_INVALID", "replay contains an unknown question ID"
                ) from error
            if sum(question.answer_type == "prediction" for question in selected) != 1:
                raise PaperLabError("CONTENT_INVALID", "full replay must include one prediction")
        if review_due:
            due = queue.due_ids()
            selected = tuple(question for question in selected if question.id in due)
            if not selected:
                print("No review questions are due.")
                return 0
        session = store.create(content.paper_id, content.source_version, review_mode=review_due)
        session["question_ids"] = [question.id for question in selected]
        store.save(session)

    selected_questions = _selected_questions(session, questions_by_id)
    print(f"Session: {session['session_id']}  State: {session['state']}")

    if session["state"] == "ORIENTATION":
        print(f"Guide: {content.guide_path}")
        print("Reviewed answers appear only after you answer or explicitly skip.")
        transition(session, "ORIENTATION", "ACTIVE_RECALL")
        store.save(session)

    if session["state"] in {"ACTIVE_RECALL", "REVIEW_RECALL"}:
        _run_questions(session, selected_questions, io, queue, store)
        if session["state"] == "REVIEW_RECALL":
            transition(session, "REVIEW_RECALL", "COMPLETE")
        else:
            transition(session, "ACTIVE_RECALL", "PREDICTION")
        store.save(session)

    if session["state"] == "PREDICTION":
        prediction = _prediction_response(session, selected_questions)
        print(f"Prediction locked: {prediction['answer']}")
        transition(session, "PREDICTION", "CONTRACT_REVIEW")
        store.save(session)

    if session["state"] == "CONTRACT_REVIEW":
        policy = _paper_policy(project_root, slug)
        _show_contract(policy, content.demo_challenge)
        approval = io.approval()
        if approval.strip().casefold() != "approve":
            print("Execution not approved; resume this session to review the contract again.")
            store.save(session)
            return 1
        session["approval"] = {"value": "approve", "approved_at": utc_now()}
        transition(session, "CONTRACT_REVIEW", "APPROVED")
        store.save(session)

    if session["state"] == "APPROVED":
        transition(session, "APPROVED", "RUNNING")
        store.save(session)

    if session["state"] == "RUNNING":
        receipt = execute_run(project_root, slug)
        challenge_receipt = execute_run(
            project_root, slug, implementation_id=content.demo_challenge
        )
        session["receipt_json"] = receipt["receipt_json"]
        session["challenge_receipt_json"] = challenge_receipt["receipt_json"]
        session["run_verdict"] = receipt["verdict"]
        session["challenge_verdict"] = challenge_receipt["verdict"]
        if receipt["verdict"] != "PASS" or challenge_receipt["verdict"] != "FAIL":
            raise PaperLabError(
                "SESSION_EVIDENCE_UNEXPECTED",
                f"study execution expected a valid PASS and {content.demo_challenge} FAIL",
            )
        transition(session, "RUNNING", "RESULT_REVIEW")
        store.save(session)
        print(f"Run verdict: {receipt['verdict']}  Receipt: {receipt['receipt_json']}")
        print(
            f"{content.demo_challenge.capitalize()} challenge: {challenge_receipt['verdict']}  "
            f"Receipt: {challenge_receipt['receipt_json']}"
        )

    if session["state"] == "RESULT_REVIEW":
        prediction_question = next(
            question for question in selected_questions if question.answer_type == "prediction"
        )
        prediction = _response(session, prediction_question.id)
        print(f"Reviewed prediction: {prediction_question.reviewed_answer}")
        print(f"Why it matters: {prediction_question.why_it_matters}")
        assessment = io.self_assessment(prediction_question)
        reveal_answer(
            prediction,
            prediction_question,
            objective_passed=None,
            self_assessment=assessment,
        )
        queue.schedule(
            prediction_question.id,
            objective_passed=None,
            self_assessment=assessment,
        )
        transition(session, "RESULT_REVIEW", "REFLECTION")
        store.save(session)

    if session["state"] == "REFLECTION":
        session["reflection"] = io.reflection()
        session["misconception"] = io.misconception()
        transition(session, "REFLECTION", "COMPLETE")
        store.save(session)

    if session["state"] == "COMPLETE":
        if export_path:
            export_session(session, selected_questions, export_path)
            print(f"Exported: {export_path}")
        print(f"Session complete: {session['session_id']}")
        return 0

    raise PaperLabError("SESSION_STATE_INVALID", f"unsupported state: {session['state']}")


def study_status(project_root: Path, slug: str) -> dict:
    load_study_content(project_root, slug)
    sessions = SessionStore(project_root, slug).list_sessions()
    queue = ReviewQueue(project_root, slug).summary()
    return {
        "paper_slug": slug,
        "sessions": [
            {
                "session_id": session["session_id"],
                "state": session["state"],
                "updated_at": session["updated_at"],
            }
            for session in sessions
        ],
        "review_queue": queue,
    }


def run_demo(project_root: Path, slug: str) -> int:
    content = load_study_content(project_root, slug)
    export_path = project_root / ".paperlab" / "exports" / f"{slug}-demo.md"
    return run_study(
        project_root,
        slug,
        replay_path=content.demo_path,
        export_path=export_path,
    )


def export_session(session: dict, questions: tuple[Question, ...], path: Path) -> None:
    question_map = {question.id: question for question in questions}
    lines = [
        f"# PaperLab session {session['session_id']}",
        "",
        f"- Paper: `{session['paper_id']}`",
        f"- Source: `{session['source_version']}`",
        f"- State: `{session['state']}`",
        f"- Receipt: `{session.get('receipt_json')}`",
        f"- Challenge receipt: `{session.get('challenge_receipt_json')}`",
        "",
        "## Responses",
        "",
    ]
    for response in session["responses"]:
        question = question_map[response["question_id"]]
        lines.extend(
            [
                f"### {question.id}: {question.prompt}",
                "",
                f"- Answer type: `{question.answer_type}`",
                f"- Your answer: {response['answer']}",
                f"- Confidence: {response['confidence']}/5",
                f"- Reviewed answer: {response.get('reviewed_answer')}",
                f"- Objective result: {response.get('objective_passed')}",
                f"- Self-assessment: {response.get('self_assessment')}",
                f"- Source: {question.source['url']} - {question.source['section']}, {question.source['locator']}",
                "",
            ]
        )
    lines.extend(
        [
            "## Reflection",
            "",
            session.get("reflection") or "",
            "",
            "## Misconception to revisit",
            "",
            session.get("misconception") or "",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))


def _run_questions(
    session: dict,
    questions: tuple[Question, ...],
    io: "_StudyIO",
    queue: ReviewQueue,
    store: SessionStore,
) -> None:
    for question in questions[session["question_index"] :]:
        print(f"\nQuestion [{question.answer_type}]: {question.prompt}")
        if question.choices:
            for key, choice in question.choices.items():
                print(f"  {key}. {choice}")
        print(f"Source: {question.source['section']} - {question.source['locator']}")
        answer, confidence = io.answer(question)
        response = record_answer(session, question, answer, confidence)
        store.save(session)
        if question.answer_type == "prediction":
            print("Prediction recorded. Feedback is withheld until after execution.")
            continue

        objective = check_objective(question, answer)
        print(f"Reviewed answer: {question.reviewed_answer}")
        print(f"Why it matters: {question.why_it_matters}")
        if objective is not None:
            print(f"Objective check: {'correct' if objective else 'incorrect'}")
            assessment = None
        else:
            assessment = io.self_assessment(question)
        reveal_answer(
            response,
            question,
            objective_passed=objective,
            self_assessment=assessment,
        )
        queue.schedule(
            question.id,
            objective_passed=objective,
            self_assessment=assessment,
        )
        store.save(session)


def _selected_questions(
    session: dict, questions_by_id: dict[str, Question]
) -> tuple[Question, ...]:
    try:
        return tuple(questions_by_id[question_id] for question_id in session["question_ids"])
    except (KeyError, TypeError) as error:
        raise PaperLabError("SESSION_STATE_INVALID", "session question set is invalid") from error


def _prediction_response(session: dict, questions: tuple[Question, ...]) -> dict:
    prediction = next(
        (question for question in questions if question.answer_type == "prediction"), None
    )
    if prediction is None:
        raise PaperLabError("SESSION_STATE_INVALID", "session has no prediction question")
    return _response(session, prediction.id)


def _response(session: dict, question_id: str) -> dict:
    try:
        return next(item for item in session["responses"] if item["question_id"] == question_id)
    except StopIteration as error:
        raise PaperLabError(
            "SESSION_STATE_INVALID", f"question {question_id} has no response"
        ) from error


def _paper_policy(project_root: Path, slug: str) -> dict:
    path = project_root / "papers" / slug / "paper.toml"
    with path.open("rb") as stream:
        paper = tomllib.load(stream)
    return {"supported_claim": paper["supported_claim"], "non_claims": paper["non_claims"]}


def _show_contract(policy: dict, demo_challenge: str) -> None:
    print("\nExecution contract")
    print(f"Supported claim: {policy['supported_claim']}")
    print("This run does not establish:")
    for non_claim in policy["non_claims"]:
        print(f"- {non_claim}")
    print(
        f"The approved execution runs the valid public fixture and the {demo_challenge} challenge."
    )
    print("Type 'approve' to continue.")


class _StudyIO:
    def __init__(self, replay: dict | None) -> None:
        self.replay = replay

    def answer(self, question: Question) -> tuple[str, int]:
        if self.replay:
            try:
                item = self.replay["answers"][question.id]
                answer = str(item["answer"])
                confidence = int(item["confidence"])
            except (KeyError, TypeError, ValueError) as error:
                raise PaperLabError(
                    "CONTENT_INVALID", f"replay answer is incomplete for {question.id}"
                ) from error
            print(f"Replay answer: {answer} (confidence {confidence}/5)")
            return answer, confidence
        answer = input("Your answer (or 'skip'): ").strip()
        confidence = _read_confidence()
        return answer, confidence

    def self_assessment(self, question: Question) -> str:
        if self.replay:
            try:
                assessment = self.replay["answers"][question.id]["self_assessment"]
            except (KeyError, TypeError) as error:
                raise PaperLabError(
                    "CONTENT_INVALID", f"replay self-assessment is missing for {question.id}"
                ) from error
            print(f"Replay self-assessment: {assessment}")
            return assessment
        while True:
            assessment = input("Self-assessment [incorrect/partial/correct]: ").strip().casefold()
            if assessment in {"incorrect", "partial", "correct"}:
                return assessment

    def approval(self) -> str:
        if self.replay:
            approval = str(self.replay.get("approval", ""))
            print(f"Replay approval: {approval}")
            return approval
        return input("Approval: ")

    def reflection(self) -> str:
        if self.replay:
            return str(self.replay.get("reflection", ""))
        return input("What changed in your mental model? ").strip()

    def misconception(self) -> str:
        if self.replay:
            return str(self.replay.get("misconception", ""))
        return input("What misconception or open question should you revisit? ").strip()


def _read_confidence() -> int:
    while True:
        raw = input("Confidence [1-5]: ").strip()
        if raw in {"1", "2", "3", "4", "5"}:
            return int(raw)
