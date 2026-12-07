"""Fresh-subprocess empirical peak-RSS memory-scaling profiler."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..models import ScalingContract, ScalingMeasurement, ScalingResult
from ..sandbox.executor import run_in_sandbox
from .benchmarks import BenchmarkBundle

SCALING_HARNESS_TEMPLATE = '''
"""Measures peak child RSS delta for a single sequence length N."""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate  # noqa: E402


def _rss_mb() -> float:
    raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return raw / (1024.0 * 1024.0) if sys.platform == "darwin" else raw / 1024.0


def main() -> int:
    baseline_mb = _rss_mb()
    n = {n}
    d = {d}
    block_size = {block_size}
    rng = np.random.default_rng(42)
    q = rng.standard_normal((n, d), dtype=np.float64)
    k = rng.standard_normal((n, d), dtype=np.float64)
    v = rng.standard_normal((n, d), dtype=np.float64)

    fn = getattr(candidate, {entrypoint!r})
    started = time.monotonic()
    out = fn(q, k, v, causal=True, block_size=block_size)
    duration = time.monotonic() - started

    if not isinstance(out, np.ndarray) or out.shape != (n, d) or not np.all(np.isfinite(out)):
        raise ValueError("Invalid output array from candidate during scaling run")

    peak_mb = _rss_mb()
    delta_mb = max(0.0, peak_mb - baseline_mb)
    payload = {{
        "run_id": os.environ["PAPERFORGE_RUN_ID"],
        "n": n,
        "baseline_rss_mb": baseline_mb,
        "peak_rss_mb": peak_mb,
        "delta_mb": delta_mb,
        "duration_seconds": duration,
        "checksum": float(out[0, 0]),
    }}
    Path(os.environ["PAPERFORGE_OUTPUT"]).write_text(
        json.dumps(payload, allow_nan=False),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

NAIVE_REFERENCE_CODE = '''
import math
import numpy as np

def flash_attention(q, k, v, *, causal=False, block_size=32):
    del block_size
    n, d = q.shape
    scores = (q @ k.T) / math.sqrt(d)
    if causal:
        mask = np.triu(np.ones((n, n), dtype=bool), k=1)
        scores = np.where(mask, -np.inf, scores)
    m = np.max(scores, axis=-1, keepdims=True)
    w = np.exp(scores - m)
    probs = w / np.sum(w, axis=-1, keepdims=True)
    return probs @ v
'''


def run_scaling_check(
    bundle: BenchmarkBundle,
    candidate_code: str,
    *,
    sandbox_root: Path | None = None,
    include_naive_baseline: bool = True,
) -> ScalingResult | None:
    """Measure peak RSS across increasing N and verify sub-quadratic scaling."""
    contract = bundle.spec.scaling
    if contract is None:
        return None

    cand_measurements, cand_err = _measure_series(
        candidate_code,
        bundle.spec.required_function,
        contract,
        sandbox_root=sandbox_root,
    )
    if cand_err is not None or len(cand_measurements) != len(contract.ns):
        return ScalingResult(
            passed=False,
            max_allowed_exponent=contract.max_scaling_exponent,
            max_allowed_delta_mb=contract.max_peak_delta_mb_at_max_n,
            measurements=cand_measurements,
            reason_code="SCALING_RUN_FAILED",
            detail=cand_err or "Scaling measurement failed.",
        )

    cand_exp = _fit_exponent(cand_measurements)
    max_delta = cand_measurements[-1].delta_mb

    naive_measurements: list[ScalingMeasurement] = []
    naive_exp: float | None = None
    if include_naive_baseline:
        naive_measurements, _ = _measure_series(
            NAIVE_REFERENCE_CODE,
            bundle.spec.required_function,
            contract,
            sandbox_root=sandbox_root,
        )
        if len(naive_measurements) == len(contract.ns):
            naive_exp = _fit_exponent(naive_measurements)

    passed = (
        cand_exp <= contract.max_scaling_exponent
        and max_delta <= contract.max_peak_delta_mb_at_max_n
    )
    reason = None if passed else "SCALING_VIOLATION"
    detail = (
        f"Peak RSS exponent={cand_exp:.2f} (limit <={contract.max_scaling_exponent:.2f}), "
        f"delta@{contract.ns[-1]}={max_delta:.1f} MB "
        f"(limit <={contract.max_peak_delta_mb_at_max_n:.1f} MB)."
    )
    if naive_exp is not None and naive_measurements:
        detail += (
            f" Naive O(N^2) baseline: exponent={naive_exp:.2f}, "
            f"delta@{contract.ns[-1]}={naive_measurements[-1].delta_mb:.1f} MB."
        )

    return ScalingResult(
        passed=passed,
        candidate_exponent=round(cand_exp, 4),
        max_allowed_exponent=contract.max_scaling_exponent,
        candidate_max_delta_mb=round(max_delta, 3),
        max_allowed_delta_mb=contract.max_peak_delta_mb_at_max_n,
        measurements=cand_measurements,
        naive_exponent=round(naive_exp, 4) if naive_exp is not None else None,
        naive_measurements=naive_measurements,
        reason_code=reason,
        detail=detail,
    )


def _measure_series(
    code: str,
    entrypoint: str,
    contract: ScalingContract,
    *,
    sandbox_root: Path | None,
) -> tuple[list[ScalingMeasurement], str | None]:
    measurements: list[ScalingMeasurement] = []
    for n in contract.ns:
        harness = SCALING_HARNESS_TEMPLATE.format(
            n=n,
            d=contract.d,
            block_size=contract.block_size,
            entrypoint=entrypoint,
        )
        res = run_in_sandbox(
            code,
            harness,
            sandbox_root=sandbox_root,
            timeout_seconds=15.0,
            max_memory_mb=1024,
            max_cpu_seconds=12,
        )
        if res.status != "OK" or res.payload is None:
            return measurements, f"Scaling N={n} failed with {res.status}: {res.error_message}"
        p = res.payload
        measurements.append(
            ScalingMeasurement(
                n=int(p["n"]),
                delta_mb=round(float(p["delta_mb"]), 3),
                peak_rss_mb=round(float(p["peak_rss_mb"]), 3),
                baseline_rss_mb=round(float(p["baseline_rss_mb"]), 3),
                duration_seconds=round(float(p["duration_seconds"]), 4),
            )
        )
    return measurements, None


def _fit_exponent(measurements: list[ScalingMeasurement]) -> float:
    ns = np.array([m.n for m in measurements], dtype=np.float64)
    deltas = np.array([max(m.delta_mb, 0.25) for m in measurements], dtype=np.float64)
    slope, _ = np.polyfit(np.log(ns), np.log(deltas), 1)
    return float(slope)
