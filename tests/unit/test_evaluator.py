import json
from pathlib import Path

from paperlab.evaluator import evaluate
from paperlab.models import Comparison

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "papers" / "transformer-attention"


def test_deliberately_wrong_literal_fails() -> None:
    correct = json.loads((PACK / "lab" / "oracle" / "expected.json").read_text())["fixtures"][
        "public"
    ]
    wrong = json.loads((ROOT / "tests" / "fixtures" / "wrong-public-expected.json").read_text())
    comparisons = tuple(
        Comparison(metric=metric, target=target, absolute_tolerance=1e-9)
        for metric, target in wrong.items()
    )

    evaluation = evaluate(comparisons, correct)

    assert evaluation.verdict == "FAIL"
    failed = [decision.metric for decision in evaluation.decisions if not decision.passed]
    assert failed == ["unmasked_output_0_0"]
