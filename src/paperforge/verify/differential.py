"""Differential and invariant checker running untrusted candidates inside the sandbox."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..models import DifferentialCaseResult, DifferentialResult, SandboxResult
from ..sandbox.executor import run_in_sandbox
from .benchmarks import BenchmarkBundle

BATCH_HARNESS_TEMPLATE = '''
"""Sandboxed batch execution harness (isolated from independent oracle)."""
from __future__ import annotations

import json
import os
import resource
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate  # noqa: E402


def _to_jsonable(obj):
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (tuple, list)):
        return [_to_jsonable(item) for item in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    return obj


def main() -> int:
    cases = json.loads(Path("cases.json").read_text(encoding="utf-8"))
    fn = getattr(candidate, {entrypoint!r})
    outputs = {{}}
    for case in cases:
        kwargs = {{}}
        for key, val in case["inputs"].items():
            if isinstance(val, list):
                kwargs[key] = np.asarray(val, dtype=np.float64)
            else:
                kwargs[key] = val
        result = fn(**kwargs)
        jsonable = _to_jsonable(result)
        try:
            json.dumps(jsonable, allow_nan=False)
        except ValueError:
            outputs[case["case_id"]] = {{"__non_finite__": True}}
        else:
            outputs[case["case_id"]] = jsonable

    raw_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_mb = raw_rss / (1024.0 * 1024.0) if sys.platform == "darwin" else raw_rss / 1024.0
    payload = {{
        "run_id": os.environ["PAPERFORGE_RUN_ID"],
        "peak_rss_mb": peak_rss_mb,
        "outputs": outputs,
    }}
    Path(os.environ["PAPERFORGE_OUTPUT"]).write_text(
        json.dumps(payload, allow_nan=False),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def run_batch_in_sandbox(
    bundle: BenchmarkBundle,
    candidate_code: str,
    cases: list[dict[str, Any]],
    *,
    sandbox_root: Path | None = None,
    timeout_seconds: float = 15.0,
) -> SandboxResult:
    harness = BATCH_HARNESS_TEMPLATE.format(entrypoint=bundle.spec.required_function)
    return run_in_sandbox(
        candidate_code,
        harness,
        sandbox_root=sandbox_root,
        timeout_seconds=timeout_seconds,
        max_memory_mb=512,
        extra_files={"cases.json": json.dumps(cases)},
    )


def run_differential_checks(
    bundle: BenchmarkBundle,
    candidate_code: str,
    *,
    sandbox_root: Path | None = None,
) -> DifferentialResult:
    """Execute deterministic & invariant cases in sandbox and check against isolated oracle."""
    cases = bundle.oracle_module.deterministic_cases()
    sandbox_res = run_batch_in_sandbox(bundle, candidate_code, cases, sandbox_root=sandbox_root)
    if sandbox_res.status != "OK" or sandbox_res.payload is None:
        return DifferentialResult(
            passed=False,
            reason_code=sandbox_res.status,
            summary=sandbox_res.error_message or f"Sandbox failed: {sandbox_res.status}",
        )

    outputs = sandbox_res.payload.get("outputs", {})
    case_results: list[DifferentialCaseResult] = []
    first_reason: str | None = None

    for case in cases:
        cid = case["case_id"]
        if cid not in outputs:
            case_results.append(
                DifferentialCaseResult(
                    case_id=cid,
                    passed=False,
                    reason_code="RESULT_MISSING",
                    detail=f"Missing output for case {cid}.",
                )
            )
            first_reason = first_reason or "RESULT_MISSING"
            continue

        if isinstance(outputs[cid], dict) and outputs[cid].get("__non_finite__"):
            case_results.append(
                DifferentialCaseResult(
                    case_id=cid,
                    passed=False,
                    reason_code="NON_FINITE_OUTPUT",
                    detail=f"Candidate produced NaN or Inf on case '{cid}'.",
                )
            )
            first_reason = first_reason or "NON_FINITE_OUTPUT"
            continue

        passed, abs_err, rel_err, detail, reason = bundle.oracle_module.evaluate_case(
            case,
            outputs[cid],
            atol=bundle.spec.atol,
            rtol=bundle.spec.rtol,
            all_outputs=outputs,
        )
        case_results.append(
            DifferentialCaseResult(
                case_id=cid,
                passed=passed,
                max_abs_err=abs_err if abs_err != float("inf") else None,
                max_rel_err=rel_err if rel_err != float("inf") else None,
                reason_code=reason,
                detail=detail,
            )
        )
        if not passed and first_reason is None:
            first_reason = reason or "DIFFERENTIAL_MISMATCH"

    all_ok = all(item.passed for item in case_results)
    summary = (
        f"All {len(case_results)} differential & invariant cases passed."
        if all_ok
        else f"Failed {sum(not c.passed for c in case_results)}/{len(case_results)} cases "
        f"({first_reason})."
    )
    return DifferentialResult(
        passed=all_ok,
        cases=case_results,
        reason_code=None if all_ok else first_reason,
        summary=summary,
    )


def run_single_probe(
    bundle: BenchmarkBundle,
    candidate_code: str,
    case: dict[str, Any],
    *,
    sandbox_root: Path | None = None,
) -> DifferentialCaseResult:
    """Execute one custom or red-team adversarial probe case inside the sandbox."""
    sandbox_res = run_batch_in_sandbox(bundle, candidate_code, [case], sandbox_root=sandbox_root)
    if sandbox_res.status != "OK" or sandbox_res.payload is None:
        return DifferentialCaseResult(
            case_id=case["case_id"],
            passed=False,
            reason_code=sandbox_res.status,
            detail=sandbox_res.error_message or f"Sandbox failure: {sandbox_res.status}",
        )
    outputs = sandbox_res.payload.get("outputs", {})
    raw_out = outputs.get(case["case_id"])
    if isinstance(raw_out, dict) and raw_out.get("__non_finite__"):
        return DifferentialCaseResult(
            case_id=case["case_id"],
            passed=False,
            reason_code="NON_FINITE_OUTPUT",
            detail=f"Candidate produced NaN or Inf on probe '{case['case_id']}'.",
        )
    passed, abs_err, rel_err, detail, reason = bundle.oracle_module.evaluate_case(
        case,
        raw_out,
        atol=bundle.spec.atol,
        rtol=bundle.spec.rtol,
        all_outputs=outputs,
    )
    return DifferentialCaseResult(
        case_id=case["case_id"],
        passed=passed,
        max_abs_err=abs_err if abs_err != float("inf") else None,
        max_rel_err=rel_err if rel_err != float("inf") else None,
        reason_code=reason,
        detail=detail,
    )
