import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CLI = Path(sys.executable).with_name("paperlab")
PACKS = {
    "bahdanau-attention": "uniform-alignment",
    "neural-turing-machine": "no-sharpening",
    "resnet-residual": "missing-shortcut",
}


@pytest.mark.parametrize("slug", PACKS)
@pytest.mark.parametrize("fixture", ["public", "challenge"])
def test_additional_valid_implementation_passes(slug: str, fixture: str) -> None:
    result = _run(slug, "--fixture", fixture)

    assert result.returncode == 0, result.stderr
    receipt = json.loads(result.stdout)
    assert receipt["verdict"] == "PASS"
    assert receipt["fixture_id"] == fixture
    assert receipt["provenance"]["clean"] is True


@pytest.mark.parametrize(("slug", "mutant"), PACKS.items())
def test_additional_demo_mutation_is_rejected(slug: str, mutant: str) -> None:
    result = _run(slug, "--implementation", mutant)

    assert result.returncode == 1, result.stderr
    receipt = json.loads(result.stdout)
    assert receipt["verdict"] == "FAIL"
    assert receipt["reason_codes"] == ["METRIC_MISMATCH"]
    assert any(not metric["passed"] for metric in receipt["metrics"])


@pytest.mark.parametrize(("slug", "mutant"), PACKS.items())
def test_additional_demo_completes_valid_and_mutated_runs(slug: str, mutant: str) -> None:
    result = subprocess.run(
        [str(CLI), "demo", slug],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Run verdict: PASS" in result.stdout
    assert f"{mutant.capitalize()} challenge: FAIL" in result.stdout
    assert "Session complete:" in result.stdout


def _run(slug: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(CLI), "run", slug, *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
