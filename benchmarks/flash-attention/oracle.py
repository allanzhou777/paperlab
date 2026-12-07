"""Independent dense reference oracle for FlashAttention (never imported inside sandbox)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from hypothesis import strategies as st


def dense_attention_reference(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, *, causal: bool = False
) -> np.ndarray:
    """Textbook float64 dense O(N^2) attention oracle."""
    q64 = np.asarray(q, dtype=np.float64)
    k64 = np.asarray(k, dtype=np.float64)
    v64 = np.asarray(v, dtype=np.float64)
    n, d = q64.shape
    scores = (q64 @ k64.T) / math.sqrt(d)
    if causal:
        mask = np.triu(np.ones((n, n), dtype=bool), k=1)
        scores = np.where(mask, -np.inf, scores)
    row_max = np.max(scores, axis=-1, keepdims=True)
    shifted = scores - row_max
    weights = np.exp(shifted)
    probs = weights / np.sum(weights, axis=-1, keepdims=True)
    return probs @ v64


def deterministic_cases() -> list[dict[str, Any]]:
    rng = np.random.default_rng(2026)

    # Case 1: Asymmetric 4x3 public sanity check
    q1 = np.array(
        [[1.0, 0.2, -0.5], [0.0, 1.1, 0.4], [-0.7, 0.3, 0.9], [0.5, -0.8, 0.2]],
        dtype=np.float64,
    )
    k1 = np.array(
        [[0.4, -0.6, 0.8], [1.2, 0.1, -0.3], [-0.5, 0.7, 0.2], [0.3, 0.9, -1.0]],
        dtype=np.float64,
    )
    v1 = np.array(
        [[2.0, -1.0], [0.5, 3.0], [-1.5, 0.2], [1.1, 0.8]],
        dtype=np.float64,
    )

    # Case 2: Non-divisible prime N=17, block_size=4, causal=True (forces fully masked upper tiles!)
    q2 = rng.standard_normal((17, 5))
    k2 = rng.standard_normal((17, 5))
    v2 = rng.standard_normal((17, 7))

    # Case 3: Extreme logits (+/- 500 scaling) to expose missing max-shift overflow / NaN
    q3 = rng.standard_normal((9, 4)) * 25.0
    k3 = rng.standard_normal((9, 4)) * 25.0
    v3 = rng.standard_normal((9, 4))

    # Case 4: Causal future-perturbation pair (same prefix, wildly different last token)
    q4 = rng.standard_normal((10, 4))
    k4_a = rng.standard_normal((10, 4))
    v4_a = rng.standard_normal((10, 4))
    k4_b = k4_a.copy()
    v4_b = v4_a.copy()
    k4_b[5:] += 50.0
    v4_b[5:] -= 100.0

    # Case 5: Single token N=1
    q5 = np.array([[0.3, -0.7, 1.2]], dtype=np.float64)
    k5 = np.array([[-0.4, 0.9, 0.1]], dtype=np.float64)
    v5 = np.array([[3.5, -2.5]], dtype=np.float64)

    return [
        {
            "case_id": "asymmetric_unmasked",
            "inputs": {
                "q": q1.tolist(),
                "k": k1.tolist(),
                "v": v1.tolist(),
                "causal": False,
                "block_size": 2,
            },
            "meta": {"kind": "exact"},
        },
        {
            "case_id": "prime_length_causal_multi_tile",
            "inputs": {
                "q": q2.tolist(),
                "k": k2.tolist(),
                "v": v2.tolist(),
                "causal": True,
                "block_size": 4,
            },
            "meta": {"kind": "exact"},
        },
        {
            "case_id": "extreme_logits_stability",
            "inputs": {
                "q": q3.tolist(),
                "k": k3.tolist(),
                "v": v3.tolist(),
                "causal": True,
                "block_size": 3,
            },
            "meta": {"kind": "exact"},
        },
        {
            "case_id": "causal_perturbation_base",
            "inputs": {
                "q": q4.tolist(),
                "k": k4_a.tolist(),
                "v": v4_a.tolist(),
                "causal": True,
                "block_size": 3,
            },
            "meta": {"kind": "causal_base", "pair_id": "causal_perturbation_future_changed"},
        },
        {
            "case_id": "causal_perturbation_future_changed",
            "inputs": {
                "q": q4.tolist(),
                "k": k4_b.tolist(),
                "v": v4_b.tolist(),
                "causal": True,
                "block_size": 3,
            },
            "meta": {"kind": "causal_perturbed", "prefix_len": 5},
        },
        {
            "case_id": "single_token_edge",
            "inputs": {
                "q": q5.tolist(),
                "k": k5.tolist(),
                "v": v5.tolist(),
                "causal": True,
                "block_size": 8,
            },
            "meta": {"kind": "exact"},
        },
    ]


def sample_from_hypothesis(draw: Any) -> dict[str, Any]:
    n = draw(st.integers(min_value=1, max_value=23))
    d = draw(st.integers(min_value=1, max_value=12))
    dv = draw(st.integers(min_value=1, max_value=10))
    block_size = draw(st.integers(min_value=1, max_value=16))
    causal = draw(st.booleans())
    scale_mag = draw(st.sampled_from([0.1, 1.0, 10.0, 50.0]))
    seed = draw(st.integers(min_value=0, max_value=100_000))
    rng = np.random.default_rng(seed)
    q = rng.standard_normal((n, d)) * scale_mag
    k = rng.standard_normal((n, d)) * scale_mag
    v = rng.standard_normal((n, dv))
    return {
        "case_id": f"hyp_n{n}_d{d}_b{block_size}_c{int(causal)}_s{seed}",
        "inputs": {
            "q": q.tolist(),
            "k": k.tolist(),
            "v": v.tolist(),
            "causal": causal,
            "block_size": block_size,
        },
        "meta": {"kind": "exact", "n": n, "d": d, "block_size": block_size, "causal": causal},
    }


def evaluate_case(
    case: dict[str, Any],
    raw_output: Any,
    *,
    atol: float,
    rtol: float,
    all_outputs: dict[str, Any] | None = None,
) -> tuple[bool, float, float, str, str | None]:
    """Compare candidate output against independent dense oracle & invariants."""
    inputs = case["inputs"]
    q = np.asarray(inputs["q"], dtype=np.float64)
    k = np.asarray(inputs["k"], dtype=np.float64)
    v = np.asarray(inputs["v"], dtype=np.float64)
    causal = bool(inputs["causal"])

    try:
        cand = np.asarray(raw_output, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        return False, float("inf"), float("inf"), f"Non-array output: {exc}", "SHAPE_MISMATCH"

    expected = dense_attention_reference(q, k, v, causal=causal)
    if cand.shape != expected.shape:
        return (
            False,
            float("inf"),
            float("inf"),
            f"Shape mismatch: expected {expected.shape}, got {cand.shape}",
            "SHAPE_MISMATCH",
        )
    if not np.all(np.isfinite(cand)):
        return (
            False,
            float("inf"),
            float("inf"),
            "Candidate produced non-finite (NaN/Inf) entries.",
            "NON_FINITE_OUTPUT",
        )

    abs_err = float(np.max(np.abs(cand - expected)))
    rel_err = float(np.max(np.abs(cand - expected) / np.maximum(np.abs(expected), 1e-12)))
    if not np.allclose(cand, expected, atol=atol, rtol=rtol):
        return (
            False,
            abs_err,
            rel_err,
            f"Differential mismatch vs dense oracle: max_abs={abs_err:.3e}, max_rel={rel_err:.3e}",
            "DIFFERENTIAL_MISMATCH",
        )

    meta = case.get("meta", {})
    if meta.get("kind") == "causal_perturbed" and all_outputs is not None:
        base_raw = all_outputs.get("causal_perturbation_base")
        if base_raw is not None:
            base_arr = np.asarray(base_raw, dtype=np.float64)
            prefix = int(meta["prefix_len"])
            leak = float(np.max(np.abs(cand[:prefix] - base_arr[:prefix])))
            if leak > 1e-11:
                return (
                    False,
                    leak,
                    leak,
                    f"Causal leakage detected on prefix [: {prefix}]: delta={leak:.3e}",
                    "CAUSAL_LEAKAGE",
                )

    return True, abs_err, rel_err, "Matched dense oracle within tolerance.", None
