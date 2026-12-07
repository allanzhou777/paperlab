"""Verification tests: prove 4-layer verifier accepts valid FlashAttention and kills defects."""

from __future__ import annotations

from pathlib import Path

from paperforge.verify.benchmarks import load_benchmark
from paperforge.verify.pipeline import verify_candidate

PROJECT_ROOT = Path(__file__).resolve().parents[2]

VALID_FLASH_ATTENTION = """
from __future__ import annotations
import math
import numpy as np

def flash_attention(
    q: np.ndarray,
    k: np.ndarray,
    v: np.ndarray,
    *,
    causal: bool = False,
    block_size: int = 32,
) -> np.ndarray:
    n, d = q.shape
    dv = v.shape[1]
    out = np.zeros((n, dv), dtype=np.float64)
    scale = 1.0 / math.sqrt(d)
    for i in range(0, n, block_size):
        qi = q[i : i + block_size]
        bi = qi.shape[0]
        m_i = np.full((bi, 1), -np.inf, dtype=np.float64)
        l_i = np.zeros((bi, 1), dtype=np.float64)
        acc = np.zeros((bi, dv), dtype=np.float64)
        j_end = min(n, i + bi) if causal else n
        for j in range(0, j_end, block_size):
            kj = k[j : j + block_size]
            vj = v[j : j + block_size]
            s = (qi @ kj.T) * scale
            if causal:
                r_idx = np.arange(i, i + bi)[:, None]
                c_idx = np.arange(j, j + kj.shape[0])[None, :]
                s = np.where(r_idx < c_idx, -np.inf, s)
            valid = np.any(np.isfinite(s), axis=-1, keepdims=True)
            s_safe = np.where(valid, s, 0.0)
            m_ij = np.max(s_safe, axis=-1, keepdims=True)
            m_new = np.where(valid, np.maximum(m_i, m_ij), m_i)
            alpha = np.where(np.isfinite(m_i) & valid, np.exp(m_i - m_new), 1.0)
            p = np.where(valid & np.isfinite(s), np.exp(s - m_new), 0.0)
            l_new = alpha * l_i + np.sum(p, axis=-1, keepdims=True)
            acc = alpha * acc + p @ vj
            m_i = m_new
            l_i = l_new
        out[i : i + bi] = acc / l_i
    return out
"""


def test_flash_attention_passes_all_four_layers(tmp_path: Path) -> None:
    bundle = load_benchmark(PROJECT_ROOT, "flash-attention")
    report = verify_candidate(
        bundle,
        VALID_FLASH_ATTENTION,
        sandbox_root=tmp_path,
        run_properties=True,
        run_scaling=True,
        run_mutations=True,
    )
    assert report.verdict == "PASS", report.model_dump_json(indent=2)
    assert report.differential is not None and report.differential.passed
    assert report.properties is not None and report.properties.passed
    assert report.scaling is not None and report.scaling.passed
    assert report.scaling.candidate_exponent is not None
    assert report.scaling.naive_exponent is not None
    assert report.scaling.candidate_exponent < 1.25
    assert report.scaling.naive_exponent > 1.5
    assert report.mutations is not None and report.mutations.kill_rate >= 0.8


def test_flash_attention_bad_implementations_fail_for_expected_reasons(tmp_path: Path) -> None:
    bundle = load_benchmark(PROJECT_ROOT, "flash-attention")
    bad_dir = bundle.directory / "bad_implementations"

    # 1. Naive quadratic passes diff/properties, FAILS empirical O(N) scaling
    naive_code = (bad_dir / "naive_quadratic.py").read_text()
    naive_rep = verify_candidate(
        bundle, naive_code, sandbox_root=tmp_path, run_properties=True, run_scaling=True
    )
    assert naive_rep.verdict == "FAIL"
    assert naive_rep.differential is not None and naive_rep.differential.passed
    assert naive_rep.properties is not None and naive_rep.properties.passed
    assert "SCALING_VIOLATION" in naive_rep.reason_codes

    # 2. Missing sqrt(d) scaling fails differential
    ms_rep = verify_candidate(
        bundle,
        (bad_dir / "missing_scale.py").read_text(),
        sandbox_root=tmp_path,
        run_properties=False,
        run_scaling=False,
    )
    assert ms_rep.verdict == "FAIL"
    assert "DIFFERENTIAL_MISMATCH" in ms_rep.reason_codes

    # 3. Missing causal mask fails differential
    mc_rep = verify_candidate(
        bundle,
        (bad_dir / "missing_causal_mask.py").read_text(),
        sandbox_root=tmp_path,
        run_properties=False,
        run_scaling=False,
    )
    assert mc_rep.verdict == "FAIL"
    assert "DIFFERENTIAL_MISMATCH" in mc_rep.reason_codes

    # 4. Naive causal NaN (-inf - (-inf)) fails with NON_FINITE_OUTPUT
    nan_rep = verify_candidate(
        bundle,
        (bad_dir / "naive_causal_nan.py").read_text(),
        sandbox_root=tmp_path,
        run_properties=False,
        run_scaling=False,
    )
    assert nan_rep.verdict == "FAIL"
    assert "NON_FINITE_OUTPUT" in nan_rep.reason_codes

    # 5. Cheat import blocked by AST guard before execution
    cheat_rep = verify_candidate(
        bundle,
        (bad_dir / "cheat_import.py").read_text(),
        sandbox_root=tmp_path,
    )
    assert cheat_rep.verdict == "FAIL"
    assert "AST_POLICY_VIOLATION" in cheat_rep.reason_codes
