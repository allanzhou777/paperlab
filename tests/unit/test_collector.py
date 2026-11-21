import json
from pathlib import Path

import pytest

from paperlab.collector import collect_metrics
from paperlab.errors import PaperLabError

RUN_ID = "test-run"
EXPECTED = {"score"}


def _payload(metrics: dict, *, run_id: str = RUN_ID) -> dict:
    return {"schema_version": 1, "run_id": run_id, "metrics": metrics}


def test_collects_strict_finite_metrics(tmp_path: Path) -> None:
    output = tmp_path / "metrics.json"
    output.write_text(json.dumps(_payload({"score": 1.25})))

    assert collect_metrics(output, tmp_path, RUN_ID, EXPECTED) == {"score": 1.25}


@pytest.mark.parametrize(
    ("raw", "reason_code"),
    [
        (
            '{"schema_version":1,"run_id":"test-run","metrics":{"score":1,"score":2}}',
            "RESULT_INVALID_JSON",
        ),
        ('{"schema_version":1,"run_id":"test-run","metrics":{"score":NaN}}', "RESULT_INVALID_JSON"),
        (json.dumps(_payload({"score": True})), "RESULT_SCHEMA_INVALID"),
        (json.dumps({**_payload({"score": 1}), "extra": 2}), "RESULT_SCHEMA_INVALID"),
        (json.dumps(_payload({"other": 1})), "RESULT_SCHEMA_INVALID"),
        (json.dumps(_payload({"score": 1}, run_id="old-run")), "RUN_ID_MISMATCH"),
    ],
)
def test_rejects_invalid_results(tmp_path: Path, raw: str, reason_code: str) -> None:
    output = tmp_path / "metrics.json"
    output.write_text(raw)

    with pytest.raises(PaperLabError) as caught:
        collect_metrics(output, tmp_path, RUN_ID, EXPECTED)

    assert caught.value.reason_code == reason_code


def test_rejects_missing_result(tmp_path: Path) -> None:
    with pytest.raises(PaperLabError) as caught:
        collect_metrics(tmp_path / "missing.json", tmp_path, RUN_ID, EXPECTED)

    assert caught.value.reason_code == "RESULT_MISSING"


def test_rejects_oversized_result(tmp_path: Path) -> None:
    output = tmp_path / "metrics.json"
    output.write_text(" " * 1_048_577)

    with pytest.raises(PaperLabError) as caught:
        collect_metrics(output, tmp_path, RUN_ID, EXPECTED)

    assert caught.value.reason_code == "RESULT_SCHEMA_INVALID"


def test_rejects_symlink_escape(tmp_path: Path) -> None:
    outside = tmp_path.parent / f"{tmp_path.name}-outside.json"
    outside.write_text(json.dumps(_payload({"score": 1})))
    output = tmp_path / "metrics.json"
    output.symlink_to(outside)

    with pytest.raises(PaperLabError) as caught:
        collect_metrics(output, tmp_path, RUN_ID, EXPECTED)

    assert caught.value.reason_code == "RESULT_ESCAPE"
