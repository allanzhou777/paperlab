# Independent attention oracle

This file derives the literals used by the acceptance contract without importing future production code. For each query row,

\[
S = QK^T / \sqrt{d_k},\qquad
W_{ij} = \frac{e^{S_{ij}}}{\sum_j e^{S_{ij}}},\qquad
O = WV.
\]

For causal attention, entries with `j > i` are removed before the row softmax. Let `a = 1/sqrt(2)`.

## Public 2x2 fixture

```text
Q = [[1, 0], [1, 1]]
K = [[1, 0], [0, 2]]
V = [[2, 0], [0, 4]]
```

The scaled score rows are `[a, 0]` and `[a, 2a]`.

- Row 0 weights are `[e^a/(e^a+1), 1/(e^a+1)]`.
- Row 1 weights are `[1/(1+e^a), e^a/(1+e^a)]` after subtracting the common `a`.
- Multiplication by `V` maps weights `[x, y]` to `[2x, 4y]`.

```text
unmasked weights =
[[0.6697615493266569, 0.3302384506733431],
 [0.3302384506733431, 0.6697615493266569]]

unmasked output =
[[1.3395230986533138, 1.3209538026933725],
 [0.6604769013466862, 2.6790461973066275]]
```

Causal masking forces row 0 weights to `[1, 0]`; row 1 is unchanged.

```text
causal output =
[[2.0, 0.0],
 [0.6604769013466862, 2.6790461973066275]]
future weight W[0,1] = 0.0
```

## Challenge 3x3 fixture

```text
Q = [[1, 0], [0, 1], [1, 1]]
K = [[1, 0], [0, 2], [1, -1]]
V = [[1, 0], [0, 2], [3, 1]]
```

The scaled score rows are `[a, 0, a]`, `[0, 2a, -a]`, and `[a, 2a, 0]`.

- Row 0 denominator is `2e^a + 1`.
- Row 1 denominator is `1 + e^(2a) + e^(-a)`.
- Row 2 denominator is `e^a + e^(2a) + 1`.
- Multiplication by `V` maps weights `[x, y, z]` to `[x + 3z, 2y + z]`.

```text
unmasked weights =
[[0.4011120926797859, 0.1977758146404282, 0.4011120926797859],
 [0.17837015472760462, 0.733681106496889, 0.08794873877550645],
 [0.28399540974126003, 0.575975345215362, 0.14002924504337802]]

unmasked output =
[[1.6044483707191437, 0.7966637219606423],
 [0.4422163710541239, 1.5553109517692845],
 [0.7040831448713941, 1.291979935474102]]
```

For causal row 0, only key 0 remains. For causal row 1, the allowed scores are `[0, 2a]`, producing weights `[1/(1+e^(2a)), e^(2a)/(1+e^(2a)), 0]`. Row 2 is unchanged.

```text
causal output =
[[1.0, 0.0],
 [0.19557031749304313, 1.6088593650139138],
 [0.7040831448713941, 1.291979935474102]]

future weights W[0,1], W[0,2], W[1,2] = 0.0, 0.0, 0.0
```

The asymmetry is deliberate: a column-wise softmax does not share these outputs. Gate 0 freezes these literals; Gate 1 production code must not calculate its expectations by importing this oracle.
