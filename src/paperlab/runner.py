import json
import subprocess
import sys
import uuid
from pathlib import Path

from .models import RunContract, RunResult


class RunError(RuntimeError):
    """The trusted paper-pack experiment did not produce usable Gate 1 output."""


def run_experiment(project_root: Path, contract: RunContract) -> tuple[RunResult, dict[str, float]]:
    run_id = uuid.uuid4().hex
    run_directory = project_root / ".paperlab" / "runs" / run_id
    run_directory.mkdir(parents=True)
    output_path = run_directory / contract.result_name
    command = [
        sys.executable,
        str(contract.script),
        "--fixture",
        str(contract.fixture),
        "--output",
        str(output_path),
        "--run-id",
        run_id,
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=contract.script.parent,
            capture_output=True,
            text=True,
            timeout=contract.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RunError(f"experiment exceeded {contract.timeout_seconds:g} seconds") from error

    result = RunResult(
        run_id=run_id,
        run_directory=run_directory,
        output_path=output_path,
        return_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )
    if completed.returncode != 0:
        raise RunError(f"experiment exited {completed.returncode}: {completed.stderr.strip()}")
    if not output_path.is_file():
        raise RunError("experiment did not write metrics.json")

    try:
        payload = json.loads(output_path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise RunError(f"cannot read experiment metrics: {error}") from error
    if payload.get("run_id") != run_id or payload.get("schema_version") != 1:
        raise RunError("experiment output has the wrong schema or run ID")
    metrics = payload.get("metrics")
    if not isinstance(metrics, dict):
        raise RunError("experiment output does not contain a metrics object")
    return result, metrics
