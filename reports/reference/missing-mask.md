# PaperLab receipt: FAIL

- Paper: `vaswani-2017-transformer`
- Claim: `scaled-dot-product-attention-v1`
- Fixture: `public`
- Implementation: `missing-mask`
- Run: `78c270ec336643a1b1498996f05a7033`
- Commit: `77ef0975de7c9e44e7e48dc8ccf9df5e1f5c885d`
- Clean tree: `True`

## Comparisons

| Metric | Target | Observed | Tolerance | Result |
|---|---:|---:|---:|---|
| `unmasked_output_0_0` | 1.3395230986533138 | 1.3395230986533138 | 1e-09 | PASS |
| `unmasked_output_0_1` | 1.3209538026933725 | 1.3209538026933725 | 1e-09 | PASS |
| `unmasked_output_1_0` | 0.6604769013466862 | 0.6604769013466862 | 1e-09 | PASS |
| `unmasked_output_1_1` | 2.6790461973066275 | 2.6790461973066275 | 1e-09 | PASS |
| `causal_output_0_0` | 2.0 | 1.3395230986533138 | 1e-09 | FAIL |
| `causal_output_0_1` | 0.0 | 1.3209538026933725 | 1e-09 | FAIL |
| `causal_output_1_0` | 0.6604769013466862 | 0.6604769013466862 | 1e-09 | PASS |
| `causal_output_1_1` | 2.6790461973066275 | 2.6790461973066275 | 1e-09 | PASS |
| `causal_future_weight_0_1` | 0.0 | 0.3302384506733431 | 1e-09 | FAIL |

## Limitations

- Execution uses trusted local Python and is not isolated by an OS sandbox.
- This verifies one tiny mechanism, not the paper's headline empirical results.
