# FlashAttention (Dao et al., 2022) — Mechanism Excerpt

Reference: *FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness* (Dao et al., NeurIPS 2022, Section 2.2 / Algorithm 1).

## Target Mechanism: Tiled Exact Scaled Dot-Product Attention with Online Softmax

Given query, key, and value matrices $Q, K, V \in \mathbb{R}^{N \times d}$ (with $d$ the head dimension) and optional causal mask:

Standard attention computes:
$$S = \frac{Q K^\top}{\sqrt{d}}, \quad P = \operatorname{softmax}_{\text{row}}(S_{\text{masked}}), \quad O = P V$$

Materializing $S, P \in \mathbb{R}^{N \times N}$ requires $\mathcal{O}(N^2)$ memory.

## Algorithm 1 (Single-Head Tiled Online Softmax)

Partition $Q$ into row blocks $Q_i$ of size $B_r \le \text{block\_size}$ and $K, V$ into column blocks $K_j, V_j$ of size $B_c \le \text{block\_size}$.

For each query block $Q_i$, initialize in $\mathcal{O}(B_r \cdot d)$ space:
- Output accumulator $O_i = 0 \in \mathbb{R}^{B_r \times d}$
- Running row-wise max $m_i = -\infty \in \mathbb{R}^{B_r \times 1}$
- Running row-wise normalizer $\ell_i = 0 \in \mathbb{R}^{B_r \times 1}$

For each key/value tile $(K_j, V_j)$:
1. Compute tile scores $S_{ij} = (Q_i K_j^\top) / \sqrt{d} \in \mathbb{R}^{B_r \times B_c}$.
2. If `causal=True`, mask positions where global query index $r < c$ (global key index) to $-\infty$.
3. **Numerical stability edge case (fully masked tiles):** If an entire row in $S_{ij}$ is $-\infty$ (for example, an upper-triangular tile when `causal=True`), $\tilde{m}_{ij} = -\infty$. Computing $\exp(m_i - m_i^{\text{new}})$ when $m_i = -\infty$ and $m_i^{\text{new}} = -\infty$ yields `nan` (`-inf - (-inf)`). Guard against all-$-\infty$ rows (e.g., skip unstarted tiles or treat $-\infty - (-\infty)$ as zero scaling weight and $\tilde{P}_{ij} = 0$).
4. Otherwise:
   - $\tilde{m}_{ij} = \max_{\text{row}}(S_{ij})$
   - $m_i^{\text{new}} = \max(m_i, \tilde{m}_{ij})$
   - $\alpha = \exp(m_i - m_i^{\text{new}})$ (with $\alpha = 0$ where $m_i = -\infty$)
   - $\tilde{P}_{ij} = \exp(S_{ij} - m_i^{\text{new}})$ (zero where $S_{ij} = -\infty$)
   - $\ell_i^{\text{new}} = \alpha \ell_i + \operatorname{rowsum}(\tilde{P}_{ij})$
   - $O_i \leftarrow \alpha O_i + \tilde{P}_{ij} V_j$
   - $m_i \leftarrow m_i^{\text{new}}, \quad \ell_i \leftarrow \ell_i^{\text{new}}$

After iterating over all $K_j, V_j$ tiles, normalize $O_i \leftarrow O_i / \ell_i$.

## Required Contract & Invariants
- Signature: `flash_attention(q: np.ndarray, k: np.ndarray, v: np.ndarray, *, causal: bool = False, block_size: int = 32) -> np.ndarray`
- Inputs `q, k, v` have shape `(N, d)` (support any `N >= 1`, `d >= 1`, including `N` not divisible by `block_size`).
- Must NOT materialize an $N \times N$ score or probability matrix: peak memory delta across $N \in [1024, 2048, 3072, 4096]$ must scale sub-quadratically ($\mathcal{O}(N)$ output storage, exponent $< 1.25$).
- Must remain finite and accurate under extreme logits ($\pm 10^4$) and `causal=True`.
