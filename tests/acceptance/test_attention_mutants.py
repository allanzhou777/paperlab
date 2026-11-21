import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CLI = Path(sys.executable).with_name("paperlab")


@pytest.mark.parametrize(
    ("implementation_id", "discriminator"),
    [
        ("missing-scale", "unmasked_output_0_0"),
        ("wrong-softmax-axis", "unmasked_output_0_0"),
        ("wrong-product", "unmasked_output_0_0"),
        ("mask-after-softmax", "causal_output_0_0"),
        ("missing-mask", "causal_output_0_0"),
    ],
)
def test_frozen_oracle_rejects_attention_mutant(implementation_id: str, discriminator: str) -> None:
    result = subprocess.run(
        [
            str(CLI),
            "run",
            "transformer-attention",
            "--fixture",
            "public",
            "--implementation",
            implementation_id,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    receipt = json.loads(result.stdout)
    assert receipt["verdict"] == "FAIL"
    assert receipt["reason_codes"] == ["METRIC_MISMATCH"]
    assert receipt["implementation_id"] == implementation_id
    assert receipt["provenance"]["clean"] is True
    decisions = {item["metric"]: item for item in receipt["metrics"]}
    assert decisions[discriminator]["passed"] is False
