import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = Path(sys.executable).with_name("paperlab")
REPLAY = ROOT / "papers" / "transformer-attention" / "study" / "demo-transcript.json"


def test_reviewed_replay_completes_learning_and_evidence_loop() -> None:
    export = ROOT / ".paperlab" / "exports" / "transformer-attention-demo.md"
    result = subprocess.run(
        [
            str(CLI),
            "study",
            "transformer-attention",
            "--replay",
            str(REPLAY),
            "--export",
            str(export),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.index("Prediction locked:") < result.stdout.index("Run verdict: PASS")
    assert result.stdout.index("Run verdict: PASS") < result.stdout.index(
        "Missing-mask challenge: FAIL"
    )
    assert result.stdout.index("Missing-mask challenge: FAIL") < result.stdout.index(
        "Reviewed prediction:"
    )

    session_id = _line_value(result.stdout, "Session complete: ")
    session_path = ROOT / ".paperlab" / "sessions" / "transformer-attention" / f"{session_id}.json"
    session = json.loads(session_path.read_text())
    assert session["state"] == "COMPLETE"
    assert session["approval"]["value"] == "approve"
    assert session["run_verdict"] == "PASS"
    assert session["challenge_verdict"] == "FAIL"
    assert len(session["responses"]) == 13
    assert all(response["revealed"] for response in session["responses"])
    assert Path(session["receipt_json"]).is_file()
    assert Path(session["challenge_receipt_json"]).is_file()
    assert export.is_file()
    assert "## Misconception to revisit" in export.read_text()


def _line_value(output: str, prefix: str) -> str:
    return next(
        line.removeprefix(prefix) for line in output.splitlines() if line.startswith(prefix)
    )
