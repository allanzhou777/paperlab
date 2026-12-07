"""Shared parameterized adversarial probe builder for Red-Team agent and UI workbench."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..errors import PaperForgeError


def build_probe_case(slug: str, params: dict[str, Any]) -> dict[str, Any]:
    """Deterministically build concrete inputs for a custom or Red-Team probe."""
    seed = int(params.get("seed", 1337))
    rng = np.random.default_rng(seed)

    if slug == "flash-attention":
        n = _clamp_int(params.get("n", 17), 1, 64, "n")
        d = _clamp_int(params.get("d", 5), 1, 32, "d")
        dv = _clamp_int(params.get("dv", d), 1, 32, "dv")
        block_size = _clamp_int(params.get("block_size", 4), 1, 64, "block_size")
        causal = bool(params.get("causal", True))
        logit_scale = float(params.get("logit_scale", 10.0))
        if not np.isfinite(logit_scale) or logit_scale <= 0 or logit_scale > 500.0:
            raise PaperForgeError("PROBE_INVALID", "logit_scale must be in (0, 500].")
        q = rng.standard_normal((n, d)) * logit_scale
        k = rng.standard_normal((n, d)) * logit_scale
        v = rng.standard_normal((n, dv))
        return {
            "case_id": f"probe_fa_n{n}_d{d}_b{block_size}_c{int(causal)}_s{seed}",
            "inputs": {
                "q": q.tolist(),
                "k": k.tolist(),
                "v": v.tolist(),
                "causal": causal,
                "block_size": block_size,
            },
            "meta": {
                "kind": "exact",
                "n": n,
                "d": d,
                "dv": dv,
                "block_size": block_size,
                "causal": causal,
                "logit_scale": logit_scale,
            },
        }

    if slug == "rope":
        n = _clamp_int(params.get("n", 11), 1, 64, "n")
        d = _clamp_int(params.get("d", 8), 2, 32, "d")
        if d % 2 != 0:
            raise PaperForgeError("PROBE_INVALID", "RoPE dimension d must be even.")
        base = float(params.get("base", 10000.0))
        max_pos = _clamp_int(params.get("max_pos", 2048), 1, 1_000_000, "max_pos")
        x = rng.standard_normal((n, d))
        positions = rng.integers(0, max_pos, size=(n,)).astype(np.float64)
        positions[0] = 0.0
        return {
            "case_id": f"probe_rope_n{n}_d{d}_b{int(base)}_s{seed}",
            "inputs": {"x": x.tolist(), "positions": positions.tolist(), "base": base},
            "meta": {"kind": "exact", "n": n, "d": d, "base": base, "max_pos": max_pos},
        }

    if slug == "lora":
        n = _clamp_int(params.get("n", 6), 1, 32, "n")
        d_in = _clamp_int(params.get("d_in", 8), 2, 16, "d_in")
        d_out = _clamp_int(params.get("d_out", 6), 2, 16, "d_out")
        r = _clamp_int(params.get("r", 3), 1, 8, "r")
        alpha = float(params.get("alpha", 16.0))
        zero_b = bool(params.get("zero_b", False))
        x = rng.standard_normal((n, d_in))
        w = rng.standard_normal((d_out, d_in))
        a = rng.standard_normal((r, d_in))
        b = np.zeros((d_out, r)) if zero_b else rng.standard_normal((d_out, r))
        grad_out = rng.standard_normal((n, d_out))
        return {
            "case_id": f"probe_lora_n{n}_in{d_in}_out{d_out}_r{r}_zb{int(zero_b)}_s{seed}",
            "inputs": {
                "x": x.tolist(),
                "w": w.tolist(),
                "a": a.tolist(),
                "b": b.tolist(),
                "grad_out": grad_out.tolist(),
                "alpha": alpha,
            },
            "meta": {
                "kind": "lora_zero_b" if zero_b else "lora_full",
                "n": n,
                "d_in": d_in,
                "d_out": d_out,
                "r": r,
                "alpha": alpha,
                "zero_b": zero_b,
            },
        }

    raise PaperForgeError("BENCHMARK_NOT_FOUND", f"No probe builder for '{slug}'.")


def _clamp_int(val: Any, low: int, high: int, name: str) -> int:
    try:
        num = int(val)
    except (TypeError, ValueError) as exc:
        raise PaperForgeError("PROBE_INVALID", f"Invalid integer for '{name}': {val}") from exc
    if num < low or num > high:
        raise PaperForgeError("PROBE_INVALID", f"'{name}' must be between {low} and {high}.")
    return num
