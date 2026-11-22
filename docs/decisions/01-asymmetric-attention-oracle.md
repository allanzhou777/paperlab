# Decision 1: replace the symmetric attention oracle

## Claim or hypothesis

The first proposed 2x2 fixture used identity-like `Q = K`. It appeared hand-checkable and was initially considered sufficient to catch a wrong softmax axis.

## Bounded agent request

Select a tiny deterministic attention fixture and independent oracle that discriminate missing scaling, wrong softmax axis, wrong matrix product, masking after softmax, and missing masking without importing production code.

## Observation

For the symmetric identity score matrix, row-wise and column-wise softmax produce the same matrix: every row and corresponding column have the same two logits and denominator. That fixture therefore cannot expose the axis mutation even though both computations look numerically plausible.

The replacement public fixture makes `Q != K` and produces a non-symmetric score matrix. The committed `wrong-softmax-axis` implementation now fails seven comparisons; its first discriminator is `unmasked_output_0_0`. The 3x3 challenge fixture is independently asymmetric as well.

## Human decision

Reject the symmetric fixture before implementing the evaluator. Freeze the asymmetric 2x2 and 3x3 literals, derivation, and black-box contract instead. Do not weaken the test to accept an implementation merely because it produces normalized weights.

## Changed files and commits

- Contract-first baseline: commit `bd0490d`
- Mutation evidence: commit `5417323`
- `papers/transformer-attention/lab/oracle/derivation.md`
- `papers/transformer-attention/lab/fixtures/{public,challenge}.json`
- `papers/transformer-attention/lab/mutants/wrong_softmax_axis.py`

## Acceptance command and result

```bash
uv run --offline --no-sync pytest -q tests/acceptance/test_attention_mutants.py
```

Expected: the valid implementation is handled elsewhere; all five mutants are rejected, including `wrong-softmax-axis` with `METRIC_MISMATCH`.

## Regression evidence

`tests/unit/test_oracle_discrimination.py` preserves the reason the symmetric candidate was rejected. `tests/acceptance/test_attention_mutants.py` proves the chosen asymmetric contract rejects the actual committed mutation through the public CLI.

## Remaining limitation

Two finite fixtures cannot prove the implementation correct for all matrices. They establish only agreement on the declared examples and rejection of the selected realistic defects.
