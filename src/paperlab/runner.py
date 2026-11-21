import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from .errors import PaperLabError
from .models import RunContract, RunResult


def run_experiment(
    project_root: Path,
    contract: RunContract,
    *,
    run_id: str | None = None,
) -> RunResult:
    current_run_id = run_id or uuid.uuid4().hex
    runs_directory = project_root / ".paperlab" / "runs"
    runs_directory.mkdir(parents=True, exist_ok=True)
    run_directory = runs_directory / current_run_id
    try:
        run_directory.mkdir()
    except FileExistsError as error:
        raise PaperLabError("RESULT_PREEXISTING", "run directory already exists") from error

    output_path = (run_directory / contract.result_name).resolve()
    if not output_path.is_relative_to(run_directory.resolve()):
        raise PaperLabError("RESULT_ESCAPE", "configured result path escapes the run directory")
    if output_path.exists() or output_path.is_symlink():
        raise PaperLabError("RESULT_PREEXISTING", "result exists before experiment launch")

    stdout_path = run_directory / "stdout.log"
    stderr_path = run_directory / "stderr.log"
    command = (
        sys.executable,
        str(contract.script),
        "--fixture",
        str(contract.fixture),
        "--output",
        str(output_path),
        "--run-id",
        current_run_id,
    )
    started_at = _utc_now()
    started_monotonic = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=contract.pack_directory,
            capture_output=True,
            text=True,
            timeout=contract.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        stdout_path.write_text(_timeout_text(error.stdout))
        stderr_path.write_text(_timeout_text(error.stderr))
        raise PaperLabError(
            "COMMAND_TIMEOUT", f"experiment exceeded {contract.timeout_seconds:g} seconds"
        ) from error

    duration = time.monotonic() - started_monotonic
    ended_at = _utc_now()
    stdout_path.write_text(completed.stdout)
    stderr_path.write_text(completed.stderr)
    if completed.returncode != 0:
        raise PaperLabError(
            "COMMAND_FAILED",
            f"experiment exited {completed.returncode}: {completed.stderr.strip()}",
        )

    return RunResult(
        run_id=current_run_id,
        run_directory=run_directory,
        output_path=output_path,
        return_code=completed.returncode,
        argv=command,
        started_at=started_at,
        ended_at=ended_at,
        duration_seconds=duration,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
    )


def _utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _timeout_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    return value.decode(errors="replace") if isinstance(value, bytes) else value
