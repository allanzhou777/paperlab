import json
import math
from pathlib import Path

from .errors import PaperLabError

MAX_RESULT_BYTES = 1_048_576


def collect_metrics(
    output_path: Path,
    run_directory: Path,
    run_id: str,
    expected_metrics: set[str],
) -> dict[str, float]:
    run_root = run_directory.resolve()
    if output_path.is_symlink():
        raise PaperLabError("RESULT_ESCAPE", "result must not be a symbolic link")
    try:
        resolved_output = output_path.resolve(strict=True)
    except FileNotFoundError as error:
        raise PaperLabError("RESULT_MISSING", "experiment did not write metrics.json") from error
    if not resolved_output.is_relative_to(run_root) or not resolved_output.is_file():
        raise PaperLabError("RESULT_ESCAPE", "result resolves outside the run directory")

    size = resolved_output.stat().st_size
    if size > MAX_RESULT_BYTES:
        raise PaperLabError("RESULT_SCHEMA_INVALID", "result exceeds the 1 MiB size limit")
    try:
        payload = json.loads(
            resolved_output.read_text(),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise PaperLabError("RESULT_INVALID_JSON", f"result is not strict JSON: {error}") from error

    if not isinstance(payload, dict) or set(payload) != {"schema_version", "run_id", "metrics"}:
        raise PaperLabError(
            "RESULT_SCHEMA_INVALID", "result has unknown or missing top-level fields"
        )
    if type(payload["schema_version"]) is not int or payload["schema_version"] != 1:
        raise PaperLabError("RESULT_SCHEMA_INVALID", "result schema_version must equal integer 1")
    if payload["run_id"] != run_id:
        raise PaperLabError("RUN_ID_MISMATCH", "result run_id does not match the current run")
    metrics = payload["metrics"]
    if not isinstance(metrics, dict) or set(metrics) != expected_metrics:
        raise PaperLabError(
            "RESULT_SCHEMA_INVALID", "result metric names do not match the contract"
        )

    normalized: dict[str, float] = {}
    for name, value in metrics.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise PaperLabError("RESULT_SCHEMA_INVALID", f"metric {name} must be numeric")
        number = float(value)
        if not math.isfinite(number):
            raise PaperLabError("RESULT_SCHEMA_INVALID", f"metric {name} must be finite")
        normalized[name] = number
    return normalized


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite constant: {value}")
