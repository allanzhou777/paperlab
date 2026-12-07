"""FlashAttention-1 Algorithm 1 bug: exp(s - m_ij) yields NaN on masked causal tiles."""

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
        for j in range(0, n, block_size):
            kj = k[j : j + block_size]
            vj = v[j : j + block_size]
            s = (qi @ kj.T) * scale
            if causal:
                r_idx = np.arange(i, i + bi)[:, None]
                c_idx = np.arange(j, j + kj.shape[0])[None, :]
                s = np.where(r_idx < c_idx, -np.inf, s)
            m_ij = np.max(s, axis=-1, keepdims=True)
            # BUG from literal Algorithm 1: when a row in causal upper tile is all -inf,
            # m_ij is -inf, so s - m_ij = -inf - (-inf) = NaN!
            p = np.exp(s - m_ij)
            l_ij = np.sum(p, axis=-1, keepdims=True)
            m_new = np.maximum(m_i, m_ij)
            alpha = np.exp(m_i - m_new)
            beta = np.exp(m_ij - m_new)
            l_new = alpha * l_i + beta * l_ij
            acc = (alpha * l_i * acc + beta * (p @ vj)) / l_new
            m_i = m_new
            l_i = l_new
        out[i : i + bi] = acc
    return out
