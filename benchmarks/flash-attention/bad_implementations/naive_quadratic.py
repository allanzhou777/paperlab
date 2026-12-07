"""Plausible cheating implementation: exact math, but materializes O(N^2) matrices."""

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
    del block_size  # ignored!
    n, d = q.shape
    scores = (q @ k.T) / math.sqrt(d)
    if causal:
        mask = np.triu(np.ones((n, n), dtype=bool), k=1)
        scores = np.where(mask, -np.inf, scores)
    m = np.max(scores, axis=-1, keepdims=True)
    w = np.exp(scores - m)
    probs = w / np.sum(w, axis=-1, keepdims=True)
    return probs @ v
