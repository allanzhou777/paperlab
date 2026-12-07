"""Black-box end-to-end CLI tests for FlashAttention offline replay, audits, and tamper check."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "paperforge", *args],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_offline_strict_replay_flash_attention() -> None:
    proc = _run_cli("run", "flash-attention", "--mode", "replay", "--strict", "--yes", "--json")
    assert proc.returncode == 0, f"flash-attention failed:\n{proc.stderr}\n{proc.stdout}"
    receipt = json.loads(proc.stdout)
    assert receipt["verdict"] == "PASS"
    assert receipt["mode"] == "replay"
    assert receipt["verification"]["differential"]["passed"] is True
    assert receipt["verification"]["properties"]["passed"] is True
    assert receipt["verification"]["mutations"]["kill_rate"] >= 0.75
    scaling = receipt["verification"]["scaling"]
    assert scaling["passed"] is True
    assert scaling["candidate_exponent"] < 1.25
    assert scaling["naive_exponent"] > 1.5


def test_cli_audit_rejects_bad_implementations() -> None:
    bad_dir = PROJECT_ROOT / "benchmarks/flash-attention/bad_implementations"

    proc_naive = _run_cli(
        "audit", "flash-attention", str(bad_dir / "naive_quadratic.py"), "--no-mutations", "--json"
    )
    assert proc_naive.returncode == 1
    rep_naive = json.loads(proc_naive.stdout)
    assert rep_naive["verdict"] == "FAIL"
    assert "SCALING_VIOLATION" in rep_naive["reason_codes"]

    proc_cheat = _run_cli("audit", "flash-attention", str(bad_dir / "cheat_import.py"), "--json")
    assert proc_cheat.returncode == 1
    rep_cheat = json.loads(proc_cheat.stdout)
    assert rep_cheat["verdict"] == "FAIL"
    assert "AST_POLICY_VIOLATION" in rep_cheat["reason_codes"]

    proc_nan = _run_cli(
        "audit",
        "flash-attention",
        str(bad_dir / "naive_causal_nan.py"),
        "--no-scaling",
        "--no-mutations",
        "--json",
    )
    assert proc_nan.returncode == 1
    rep_nan = json.loads(proc_nan.stdout)
    assert rep_nan["verdict"] == "FAIL"
    assert "NON_FINITE_OUTPUT" in rep_nan["reason_codes"]


def test_cli_strict_replay_detects_cassette_tampering(tmp_path: Path) -> None:
    orig = PROJECT_ROOT / "benchmarks/flash-attention/cassettes/verified_run.jsonl"
    tampered = tmp_path / "tampered.jsonl"
    lines = orig.read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    first["request_sha256"] = "0" * 64
    lines[0] = json.dumps(first)
    tampered.write_text("\n".join(lines) + "\n", encoding="utf-8")

    proc = _run_cli(
        "run",
        "flash-attention",
        "--mode",
        "replay",
        "--cassette",
        str(tampered),
        "--strict",
        "--yes",
    )
    assert proc.returncode == 2
    assert "CASSETTE_MISMATCH" in proc.stdout or "CASSETTE_MISMATCH" in proc.stderr
