"""Isolated subprocess sandbox with resource limits, env scrubbing, and strict output checks."""

from __future__ import annotations

import contextlib
import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from ..models import SandboxResult

MAX_RESULT_BYTES = 8 * 1024 * 1024


def run_in_sandbox(
    candidate_code: str,
    harness_code: str,
    *,
    sandbox_root: Path | None = None,
    timeout_seconds: float = 15.0,
    max_memory_mb: int = 512,
    max_cpu_seconds: int = 12,
    extra_files: dict[str, str] | None = None,
    cleanup: bool = True,
) -> SandboxResult:
    """Execute candidate + harness inside an isolated temp directory with scrubbed env & limits."""
    run_id = uuid.uuid4().hex
    if sandbox_root is not None:
        sandbox_root.mkdir(parents=True, exist_ok=True)
        run_dir = (sandbox_root / f"run_{run_id}").resolve()
        run_dir.mkdir(parents=True, exist_ok=False)
    else:
        run_dir = Path(tempfile.mkdtemp(prefix=f"paperforge_{run_id[:8]}_")).resolve()

    try:
        (run_dir / "candidate.py").write_text(candidate_code, encoding="utf-8")
        (run_dir / "harness.py").write_text(harness_code, encoding="utf-8")
        if extra_files:
            for rel_name, content in extra_files.items():
                target = (run_dir / rel_name).resolve()
                if not target.is_relative_to(run_dir):
                    return SandboxResult(
                        run_id=run_id,
                        status="RESULT_ESCAPE",
                        duration_seconds=0.0,
                        error_message=f"Extra file path escapes sandbox: {rel_name}",
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

        output_path = run_dir / "result.json"
        env = _scrubbed_env(run_dir, run_id, output_path)
        command = [sys.executable, "-I", str(run_dir / "harness.py")]

        started = time.monotonic()
        oom_event = threading.Event()
        stop_event = threading.Event()
        peak_rss_box = [0.0]

        def _preexec() -> None:
            resource.setrlimit(resource.RLIMIT_CPU, (max_cpu_seconds, max_cpu_seconds))
            resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024 * 1024, 16 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
            if sys.platform.startswith("linux"):
                mem_bytes = max_memory_mb * 1024 * 1024
                resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))

        proc = subprocess.Popen(
            command,
            cwd=str(run_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
            preexec_fn=_preexec,
        )

        watchdog = threading.Thread(
            target=_rss_watchdog,
            args=(proc.pid, max_memory_mb, oom_event, stop_event, peak_rss_box),
            daemon=True,
        )
        watchdog.start()

        timed_out = False
        stdout = ""
        stderr = ""
        try:
            stdout, stderr = proc.communicate(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_process_group(proc.pid)
            stdout, stderr = proc.communicate()
        finally:
            stop_event.set()
            watchdog.join(timeout=1.0)

        duration = time.monotonic() - started
        peak_rss_mb = peak_rss_box[0]

        if oom_event.is_set():
            return SandboxResult(
                run_id=run_id,
                status="SANDBOX_OOM",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message=f"Process exceeded memory limit ({max_memory_mb} MB).",
            )
        if timed_out:
            return SandboxResult(
                run_id=run_id,
                status="SANDBOX_TIMEOUT",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message=f"Process exceeded wall-clock timeout ({timeout_seconds:g}s).",
            )
        if proc.returncode != 0:
            return SandboxResult(
                run_id=run_id,
                status="COMMAND_FAILED",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message=stderr.strip() or f"Process exited with code {proc.returncode}.",
            )

        if output_path.is_symlink():
            return SandboxResult(
                run_id=run_id,
                status="RESULT_ESCAPE",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message="Result output path cannot be a symlink.",
            )
        resolved_output = output_path.resolve()
        if not resolved_output.is_relative_to(run_dir):
            return SandboxResult(
                run_id=run_id,
                status="RESULT_ESCAPE",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message="Result output escaped sandbox directory.",
            )
        if not resolved_output.is_file():
            return SandboxResult(
                run_id=run_id,
                status="RESULT_MISSING",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message="Harness did not produce result.json.",
            )
        if resolved_output.stat().st_size > MAX_RESULT_BYTES:
            return SandboxResult(
                run_id=run_id,
                status="RESULT_INVALID",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message="Result JSON exceeds maximum allowed size.",
            )

        raw_text = resolved_output.read_text(encoding="utf-8")
        try:
            payload = json.loads(raw_text, parse_constant=_reject_non_finite)
        except ValueError as exc:
            code = "NON_FINITE_OUTPUT" if "non-finite" in str(exc).lower() else "RESULT_INVALID"
            return SandboxResult(
                run_id=run_id,
                status=code,  # type: ignore[arg-type]
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message=f"Invalid result JSON: {exc}",
            )

        if not isinstance(payload, dict) or payload.get("run_id") != run_id:
            return SandboxResult(
                run_id=run_id,
                status="RESULT_INVALID",
                exit_code=proc.returncode,
                duration_seconds=duration,
                peak_rss_mb=peak_rss_mb,
                stdout=stdout,
                stderr=stderr,
                error_message="Result run_id mismatch or non-object JSON payload.",
            )

        reported_rss = payload.get("peak_rss_mb")
        if isinstance(reported_rss, (int, float)):
            peak_rss_mb = max(peak_rss_mb, float(reported_rss))

        return SandboxResult(
            run_id=run_id,
            status="OK",
            exit_code=proc.returncode,
            duration_seconds=duration,
            peak_rss_mb=peak_rss_mb,
            stdout=stdout,
            stderr=stderr,
            payload=payload,
        )
    finally:
        if cleanup:
            shutil.rmtree(run_dir, ignore_errors=True)


def _scrubbed_env(run_dir: Path, run_id: str, output_path: Path) -> dict[str, str]:
    safe_path = os.environ.get("PATH", "/usr/bin:/bin")
    return {
        "PATH": safe_path,
        "HOME": str(run_dir),
        "TMPDIR": str(run_dir),
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PAPERFORGE_RUN_ID": run_id,
        "PAPERFORGE_OUTPUT": str(output_path),
    }


def _rss_watchdog(
    pid: int,
    max_memory_mb: int,
    oom_event: threading.Event,
    stop_event: threading.Event,
    peak_rss_box: list[float],
) -> None:
    while not stop_event.is_set():
        rss_mb = _read_process_rss_mb(pid)
        if rss_mb is not None:
            if rss_mb > peak_rss_box[0]:
                peak_rss_box[0] = rss_mb
            if rss_mb > max_memory_mb:
                oom_event.set()
                _kill_process_group(pid)
                return
        stop_event.wait(0.05)


def _read_process_rss_mb(pid: int) -> float | None:
    completed = subprocess.run(
        ["ps", "-o", "rss=", "-p", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        return None
    raw = completed.stdout.strip()
    if not raw:
        return None
    try:
        kb = int(raw.splitlines()[0].strip())
    except ValueError:
        return None
    return kb / 1024.0


def _kill_process_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except OSError:
        with contextlib.suppress(OSError):
            os.kill(pid, signal.SIGKILL)


def _reject_non_finite(constant: str) -> Any:
    raise ValueError(f"Non-finite JSON constant rejected: {constant}")
