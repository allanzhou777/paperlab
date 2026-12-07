"""Broken tiled attention: omits 1/sqrt(d) scaling."""

from __future__ import annotations

import numpy as np


def flash_attention(
    q: np.ndarray,
    k: np.ndarray,
    v: np.ndarray,
    *,
    causal: bool = False,
    block_size: int = 32,
) -> np.ndarray:
    n, _ = q.shape
    dv = v.shape[1]
    out = np.zeros((n, dv), dtype=np.float64)
    for i in range(0, n, block_size):
        qi = q[i : i + block_size]
        bi = qi.shape[0]
        m_i = np.full((bi, 1), -np.inf, dtype=np.float64)
        l_i = np.zeros((bi, 1), dtype=np.float64)
        acc = np.zeros((bi, dv), dtype=np.float64)
        for j in range(0, n, block_size):
            kj = k[j : j + block_size]
            vj = v[j : j + block_size]
            s = qi @ kj.T  # BUG: missing / sqrt(d)
            if causal:
                r_idx = np.arange(i, i + bi)[:, None]
                c_idx = np.arange(j, j + kj.shape[0])[None, :]
                s = np.where(r_idx < c_idx, -np.inf, s)
            valid_rows = np.any(np.isfinite(s), axis=-1, keepdims=True)
            s_safe = np.where(valid_rows, s, 0.0)
            m_ij = np.max(s_safe, axis=-1, keepdims=True)
            m_new = np.where(valid_rows, np.maximum(m_i, m_ij), m_i)
            alpha = np.where(np.isfinite(m_i), np.exp(m_i - m_new), 0.0)
            p = np.where(valid_rows & np.isfinite(s), np.exp(s - m_new), 0.0)
            l_new = alpha * l_i + np.sum(p, axis=-1, keepdims=True)
            acc = alpha * acc + p @ vj
            m_i = m_new
            l_i = l_new
        out[i : i + bi] = acc / l_i
    return out
