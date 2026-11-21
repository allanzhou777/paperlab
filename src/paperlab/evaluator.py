import math
from collections.abc import Mapping, Sequence

from .models import Comparison, Evaluation, MetricDecision


def evaluate(comparisons: Sequence[Comparison], observations: Mapping[str, object]) -> Evaluation:
    decisions = tuple(_evaluate_one(comparison, observations) for comparison in comparisons)
    verdict = "PASS" if all(decision.passed for decision in decisions) else "FAIL"
    return Evaluation(verdict=verdict, decisions=decisions)


def _evaluate_one(comparison: Comparison, observations: Mapping[str, object]) -> MetricDecision:
    raw = observations.get(comparison.metric)
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return MetricDecision(
            metric=comparison.metric,
            target=comparison.target,
            observed=None,
            absolute_tolerance=comparison.absolute_tolerance,
            absolute_error=None,
            passed=False,
        )

    observed = float(raw)
    if not math.isfinite(observed):
        error = None
        passed = False
    else:
        error = abs(observed - comparison.target)
        passed = error <= comparison.absolute_tolerance
    return MetricDecision(
        metric=comparison.metric,
        target=comparison.target,
        observed=observed,
        absolute_tolerance=comparison.absolute_tolerance,
        absolute_error=error,
        passed=passed,
    )
