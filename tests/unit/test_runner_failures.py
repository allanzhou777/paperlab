from pathlib import Path

import pytest

from paperlab.errors import PaperLabError
from paperlab.models import Comparison, RunContract
from paperlab.runner import run_experiment


def test_timeout_has_stable_reason(tmp_path: Path) -> None:
    script = _script(tmp_path, "import time; time.sleep(1)")
    contract = _contract(tmp_path, script, timeout=0.01)

    with pytest.raises(PaperLabError) as caught:
        run_experiment(tmp_path, contract)

    assert caught.value.reason_code == "COMMAND_TIMEOUT"


def test_nonzero_exit_wins_over_plausible_output(tmp_path: Path) -> None:
    script = _script(
        tmp_path,
        """import argparse, json
p=argparse.ArgumentParser(); p.add_argument('--fixture'); p.add_argument('--output'); p.add_argument('--run-id'); a=p.parse_args()
open(a.output, 'w').write(json.dumps({'schema_version': 1, 'run_id': a.run_id, 'metrics': {'score': 1.0}}))
raise SystemExit(7)
""",
    )
    contract = _contract(tmp_path, script)

    with pytest.raises(PaperLabError) as caught:
        run_experiment(tmp_path, contract)

    assert caught.value.reason_code == "COMMAND_FAILED"


def test_rejects_preexisting_run_directory(tmp_path: Path) -> None:
    script = _script(tmp_path, "raise SystemExit(0)")
    contract = _contract(tmp_path, script)
    (tmp_path / ".paperlab" / "runs" / "stale").mkdir(parents=True)

    with pytest.raises(PaperLabError) as caught:
        run_experiment(tmp_path, contract, run_id="stale")

    assert caught.value.reason_code == "RESULT_PREEXISTING"


def test_rejects_result_path_traversal(tmp_path: Path) -> None:
    script = _script(tmp_path, "raise SystemExit(0)")
    contract = _contract(tmp_path, script, result_name="../escaped.json")

    with pytest.raises(PaperLabError) as caught:
        run_experiment(tmp_path, contract)

    assert caught.value.reason_code == "RESULT_ESCAPE"


def _script(directory: Path, source: str) -> Path:
    path = directory / "experiment.py"
    path.write_text(source)
    return path


def _contract(
    root: Path,
    script: Path,
    *,
    timeout: float = 1,
    result_name: str = "metrics.json",
) -> RunContract:
    fixture = root / "fixture.json"
    fixture.write_text("{}")
    contract_path = root / "repro.toml"
    contract_path.write_text("")
    oracle_path = root / "expected.json"
    oracle_path.write_text("{}")
    return RunContract(
        paper_id="paper",
        claim_id="claim",
        fixture_id="fixture",
        pack_directory=root,
        contract_path=contract_path,
        oracle_path=oracle_path,
        script=script,
        fixture=fixture,
        timeout_seconds=timeout,
        result_name=result_name,
        comparisons=(Comparison("score", 1.0, 1e-9),),
    )
