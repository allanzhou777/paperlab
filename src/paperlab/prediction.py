import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .errors import PaperLabError

EXPERIMENTS = {
    ("transformer-attention", "attention-score-storage"): Path(
        "papers/transformer-attention/lab/attention_storage.py"
    ),
    ("transformer-attention", "two-token-mask"): Path(
        "papers/transformer-attention/lab/two_token_mask.py"
    ),
}


@dataclass(frozen=True)
class ExperimentSource:
    path: Path
    display_path: str
    text: str
    sha256: str


def load_experiment_source(project_root: Path, slug: str, experiment_id: str) -> ExperimentSource:
    relative = EXPERIMENTS.get((slug, experiment_id))
    if relative is None:
        raise PaperLabError("EXPERIMENT_NOT_FOUND", "prediction experiment is not registered")
    path = (project_root / relative).resolve()
    if not path.is_relative_to(project_root.resolve()) or not path.is_file():
        raise PaperLabError("EXPERIMENT_NOT_FOUND", "prediction experiment source is missing")
    text = path.read_text()
    return ExperimentSource(
        path=path,
        display_path=relative.as_posix(),
        text=text,
        sha256=hashlib.sha256(text.encode()).hexdigest(),
    )


def run_experiment(project_root: Path, slug: str, experiment_id: str) -> dict:
    source = load_experiment_source(project_root, slug, experiment_id)
    try:
        completed = subprocess.run(
            [sys.executable, str(source.path)],
            cwd=project_root,
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise PaperLabError(
            "EXPERIMENT_FAILED", f"prediction experiment failed: {error}"
        ) from error
    if completed.returncode != 0:
        raise PaperLabError("EXPERIMENT_FAILED", "prediction experiment returned a failure")
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise PaperLabError(
            "EXPERIMENT_FAILED", "prediction experiment returned invalid JSON"
        ) from error
    _validate_result(result, experiment_id)
    result["source_path"] = source.display_path
    result["source_sha256"] = source.sha256
    return result


def _validate_result(result: object, experiment_id: str) -> None:
    if not isinstance(result, dict) or result.get("experiment") != experiment_id:
        raise PaperLabError("EXPERIMENT_FAILED", "prediction experiment identity is invalid")
    if experiment_id == "two-token-mask":
        # Equal scores average the two values. Masking leaves only token 1's value.
        if result.get("without_mask") != {"weights": [0.5, 0.5], "output": 6.0} or result.get(
            "with_mask"
        ) != {"weights": [1.0, 0.0], "output": 2.0}:
            raise PaperLabError("EXPERIMENT_FAILED", "unexpected two-token attention result")
        return
    runs = result.get("runs")
    if not isinstance(runs, list) or len(runs) != 2:
        raise PaperLabError("EXPERIMENT_FAILED", "prediction experiment returned invalid runs")
    expected_lengths = (128, 256)
    for run, tokens in zip(runs, expected_lengths, strict=True):
        if not isinstance(run, dict) or run.get("tokens") != tokens:
            raise PaperLabError("EXPERIMENT_FAILED", "prediction run lengths are invalid")
        if run.get("entries") != tokens * tokens or run.get("bytes") != tokens * tokens * 4:
            raise PaperLabError("EXPERIMENT_FAILED", "prediction allocation result is invalid")
    if result.get("entry_ratio") != 4.0 or result.get("byte_ratio") != 4.0:
        raise PaperLabError("EXPERIMENT_FAILED", "prediction ratios are invalid")
