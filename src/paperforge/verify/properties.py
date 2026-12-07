"""Hypothesis property-based fuzzer executed against the isolated oracle."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from hypothesis import HealthCheck, Phase, given, settings
from hypothesis import strategies as st

from ..models import PropertyResult
from .benchmarks import BenchmarkBundle
from .differential import run_batch_in_sandbox, run_single_probe


def run_property_checks(
    bundle: BenchmarkBundle,
    candidate_code: str,
    *,
    num_examples: int = 16,
    sandbox_root: Path | None = None,
) -> PropertyResult:
    """Sample diverse edge-case inputs via Hypothesis, batch-run in sandbox, and shrink failures."""
    sampled_cases: list[dict[str, Any]] = []

    @settings(
        max_examples=num_examples,
        database=None,
        deadline=None,
        derandomize=True,
        phases=(Phase.generate,),
        suppress_health_check=[HealthCheck.too_slow],
    )
    @given(st.data())
    def _sample(data: st.DataObject) -> None:
        case = bundle.oracle_module.sample_from_hypothesis(data.draw)
        case["case_id"] = f"hyp_{len(sampled_cases):02d}_{case['case_id']}"
        sampled_cases.append(case)

    _sample()

    sandbox_res = run_batch_in_sandbox(
        bundle,
        candidate_code,
        sampled_cases,
        sandbox_root=sandbox_root,
        timeout_seconds=20.0,
    )
    if sandbox_res.status != "OK" or sandbox_res.payload is None:
        # Bisect one by one to find the exact crashing example if batch crashed
        for case in sampled_cases:
            single = run_single_probe(bundle, candidate_code, case, sandbox_root=sandbox_root)
            if not single.passed:
                return PropertyResult(
                    passed=False,
                    num_examples_tested=len(sampled_cases),
                    counterexample=_summarize_counterexample(case),
                    reason_code=single.reason_code or sandbox_res.status,
                    detail=single.detail,
                )
        return PropertyResult(
            passed=False,
            num_examples_tested=len(sampled_cases),
            reason_code=sandbox_res.status,
            detail=sandbox_res.error_message or "Property batch failed in sandbox.",
        )

    outputs = sandbox_res.payload.get("outputs", {})
    worst_abs = 0.0
    for idx, case in enumerate(sampled_cases, start=1):
        cid = case["case_id"]
        raw_out = outputs.get(cid)
        if isinstance(raw_out, dict) and raw_out.get("__non_finite__"):
            return PropertyResult(
                passed=False,
                num_examples_tested=idx,
                counterexample=_summarize_counterexample(case),
                reason_code="NON_FINITE_OUTPUT",
                detail=f"Candidate produced NaN or Inf on Hypothesis example '{cid}'.",
            )
        passed, abs_err, _, detail, reason = bundle.oracle_module.evaluate_case(
            case,
            raw_out,
            atol=bundle.spec.atol,
            rtol=bundle.spec.rtol,
            all_outputs=outputs,
        )
        if abs_err != float("inf"):
            worst_abs = max(worst_abs, abs_err)
        if not passed:
            return PropertyResult(
                passed=False,
                num_examples_tested=idx,
                counterexample=_summarize_counterexample(case),
                max_abs_err=abs_err if abs_err != float("inf") else None,
                reason_code=reason or "PROPERTY_VIOLATION",
                detail=detail,
            )

    return PropertyResult(
        passed=True,
        num_examples_tested=len(sampled_cases),
        max_abs_err=worst_abs,
        detail=f"Passed {len(sampled_cases)} Hypothesis property examples.",
    )


def _summarize_counterexample(case: dict[str, Any]) -> dict[str, Any]:
    summary: dict[str, Any] = {"case_id": case["case_id"]}
    for key, val in case.get("inputs", {}).items():
        if isinstance(val, list):
            rows = len(val)
            cols = len(val[0]) if rows and isinstance(val[0], list) else None
            summary[f"{key}_shape"] = [rows, cols] if cols is not None else [rows]
        else:
            summary[key] = val
    if case.get("meta"):
        summary["meta"] = case["meta"]
    return summary
