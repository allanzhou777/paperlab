"""Broken tiled attention: ignores causal=True flag."""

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
    del causal  # BUG: ignores causal mask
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
        for j in range(0, n, block_size):
            kj = k[j : j + block_size]
            vj = v[j : j + block_size]
            s = (qi @ kj.T) * scale
            m_ij = np.max(s, axis=-1, keepdims=True)
            m_new = np.maximum(m_i, m_ij)
            alpha = np.where(np.isfinite(m_i), np.exp(m_i - m_new), 0.0)
            p = np.exp(s - m_new)
            l_new = alpha * l_i + np.sum(p, axis=-1, keepdims=True)
            acc = alpha * acc + p @ vj
            m_i = m_new
            l_i = l_new
        out[i : i + bi] = acc / l_i
    return out
