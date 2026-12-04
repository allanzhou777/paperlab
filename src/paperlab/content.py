import json
import math
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .errors import PaperLabError
from .prediction import EXPERIMENTS

ANSWER_TYPES = {"recall_short", "multiple_choice", "numeric", "prediction"}
CHECK_MODES = {"self_review", "exact", "numeric_tolerance", "ungraded"}
FORMULA_IDS = {
    "scaled_attention",
    "masked_attention",
    "residual_layer_norm",
    "multi_head",
    "feed_forward",
    "positional_sine",
    "positional_cosine",
    "learning_rate",
    "complexity",
    "path_length",
}


@dataclass(frozen=True)
class Question:
    id: str
    phase: str
    objective: str
    prompt: str
    answer_type: str
    reviewed_answer: str
    why_it_matters: str
    source: dict
    check: dict
    choices: dict[str, str] | None = None
    lab: dict | None = None
    formula: dict | None = None
    difficulty: str = "core"


@dataclass(frozen=True)
class StudyContent:
    paper_id: str
    source_version: str
    guide_path: Path
    questions_path: Path
    demo_path: Path
    demo_challenge: str
    questions: tuple[Question, ...]


def load_study_content(project_root: Path, slug: str) -> StudyContent:
    pack = (project_root / "papers" / slug).resolve()
    if not pack.is_dir() or pack.parent != (project_root / "papers").resolve():
        raise PaperLabError("CONTENT_INVALID", f"unknown paper pack: {slug}")
    paper = _load_toml(pack / "paper.toml")
    study = paper.get("study")
    if not isinstance(study, dict):
        raise PaperLabError("CONTENT_INVALID", "paper pack has no study configuration")
    guide_path = _pack_file(pack, study.get("guide"))
    questions_path = _pack_file(pack, study.get("questions"))
    demo_path = _pack_file(pack, study.get("demo_transcript"))
    try:
        payload = json.loads(questions_path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise PaperLabError("CONTENT_INVALID", f"cannot load study questions: {error}") from error
    if payload.get("schema_version") != 1 or payload.get("paper_id") != paper.get("id"):
        raise PaperLabError("CONTENT_INVALID", "question pack identity does not match paper.toml")

    questions = tuple(_question(item, slug) for item in payload.get("questions", []))
    if not 12 <= len(questions) <= 40:
        raise PaperLabError("CONTENT_INVALID", "version 1 requires 12-40 reviewed questions")
    if len({question.id for question in questions}) != len(questions):
        raise PaperLabError("CONTENT_INVALID", "question IDs must be unique")
    if sum(q.answer_type == "prediction" and q.lab is None for q in questions) != 1:
        raise PaperLabError("CONTENT_INVALID", "question pack requires one replay prediction")
    return StudyContent(
        paper_id=paper["id"],
        source_version=paper["source_version"],
        guide_path=guide_path,
        questions_path=questions_path,
        demo_path=demo_path,
        demo_challenge=_demo_challenge(paper),
        questions=questions,
    )


def _demo_challenge(paper: dict) -> str:
    if not isinstance(paper.get("demo_challenge"), str):
        raise PaperLabError("CONTENT_INVALID", "paper pack has no demo challenge")
    return paper["demo_challenge"]


def check_objective(question: Question, answer: str) -> bool | None:
    mode = question.check["mode"]
    if mode == "exact":
        return answer.strip().casefold() == str(question.check["expected"]).strip().casefold()
    if mode == "numeric_tolerance":
        try:
            observed = float(answer.strip())
        except ValueError:
            return False
        if not math.isfinite(observed):
            return False
        return abs(observed - float(question.check["expected"])) <= float(
            question.check["tolerance"]
        )
    return None


def load_replay(path: Path, slug: str) -> dict:
    try:
        payload = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise PaperLabError("CONTENT_INVALID", f"cannot load replay transcript: {error}") from error
    if payload.get("schema_version") != 1 or payload.get("paper_slug") != slug:
        raise PaperLabError("CONTENT_INVALID", "replay transcript identity is invalid")
    if not isinstance(payload.get("answers"), dict):
        raise PaperLabError("CONTENT_INVALID", "replay transcript has no answers object")
    return payload


def _question(item: object, slug: str) -> Question:
    if not isinstance(item, dict):
        raise PaperLabError("CONTENT_INVALID", "every question must be an object")
    required = {
        "id",
        "phase",
        "objective",
        "prompt",
        "answer_type",
        "reviewed_answer",
        "why_it_matters",
        "source",
        "check",
    }
    if not required <= set(item):
        raise PaperLabError("CONTENT_INVALID", "question is missing required fields")
    if item["answer_type"] not in ANSWER_TYPES:
        raise PaperLabError("CONTENT_INVALID", f"unknown answer type: {item['answer_type']}")
    check = item["check"]
    if not isinstance(check, dict) or check.get("mode") not in CHECK_MODES:
        raise PaperLabError("CONTENT_INVALID", f"invalid check mode for {item['id']}")
    if check["mode"] == "exact" and "expected" not in check:
        raise PaperLabError("CONTENT_INVALID", f"exact question {item['id']} has no expected value")
    if check["mode"] == "numeric_tolerance" and not {"expected", "tolerance"} <= set(check):
        raise PaperLabError("CONTENT_INVALID", f"numeric question {item['id']} is incomplete")
    choices = item.get("choices")
    if item["answer_type"] == "multiple_choice" and not isinstance(choices, dict):
        raise PaperLabError(
            "CONTENT_INVALID", f"multiple-choice question {item['id']} has no choices"
        )
    lab = item.get("lab")
    if lab is not None:
        if (
            not isinstance(lab, dict)
            or not isinstance(lab.get("id"), str)
            or (slug, lab["id"]) not in EXPERIMENTS
            or lab.get("step") not in {"understand_code", "predict"}
        ):
            raise PaperLabError("CONTENT_INVALID", f"invalid prediction lab for {item['id']}")
        if lab["step"] == "predict" and item["answer_type"] != "prediction":
            raise PaperLabError("CONTENT_INVALID", "prediction lab step must use prediction type")
    formula = item.get("formula")
    if formula is not None and (
        not isinstance(formula, dict)
        or formula.get("id") not in FORMULA_IDS
        or not isinstance(formula.get("latex"), str)
        or not isinstance(formula.get("page"), int)
        or not isinstance(formula.get("reference"), str)
    ):
        raise PaperLabError("CONTENT_INVALID", f"invalid formula metadata for {item['id']}")
    difficulty = item.get("difficulty", "core")
    if difficulty not in {"intro", "core", "stretch"}:
        raise PaperLabError("CONTENT_INVALID", f"invalid difficulty for {item['id']}")
    return Question(
        id=item["id"],
        phase=item["phase"],
        objective=item["objective"],
        prompt=item["prompt"],
        answer_type=item["answer_type"],
        reviewed_answer=item["reviewed_answer"],
        why_it_matters=item["why_it_matters"],
        source=item["source"],
        check=check,
        choices=choices,
        lab=lab,
        formula=formula,
        difficulty=difficulty,
    )


def _load_toml(path: Path) -> dict:
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise PaperLabError("CONTENT_INVALID", f"cannot load {path}: {error}") from error


def _pack_file(pack: Path, relative: object) -> Path:
    if not isinstance(relative, str):
        raise PaperLabError("CONTENT_INVALID", "study path must be a string")
    path = (pack / relative).resolve()
    if not path.is_relative_to(pack) or not path.is_file():
        raise PaperLabError("CONTENT_INVALID", f"study file is missing or escapes pack: {relative}")
    return path
