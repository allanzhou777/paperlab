import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = Path(sys.executable).with_name("paperlab")


def test_installed_cli_matches_frozen_public_and_challenge_oracles() -> None:
    assert CLI.is_file(), (
        "Gate 0 expected failure: the installed paperlab CLI does not exist yet; "
        "Gate 1 must implement it without changing the frozen oracle"
    )

    for fixture_id in ("public", "challenge"):
        result = subprocess.run(
            [str(CLI), "run", "transformer-attention", "--fixture", fixture_id],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        receipt = json.loads(result.stdout)
        assert receipt["paper_id"] == "vaswani-2017-transformer"
        assert receipt["fixture_id"] == fixture_id
        assert receipt["verdict"] == "PASS"
