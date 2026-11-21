# Attention mutation challenge

These scripts are intentionally incorrect, committed implementations. They use the same fixture, subprocess runner, strict collector, evaluator, and receipt path as the valid implementation.

| Implementation ID | Defect | Primary public-fixture discriminator |
|---|---|---|
| `missing-scale` | Omits division by `sqrt(d_k)` | `unmasked_output_0_0` |
| `wrong-softmax-axis` | Normalizes each key column across queries | `unmasked_output_0_0` |
| `wrong-product` | Computes `KQ^T` instead of `QK^T` | `unmasked_output_0_0` |
| `mask-after-softmax` | Zeros future weights after softmax without renormalizing | `causal_output_0_0` |
| `missing-mask` | Reuses unmasked weights for causal attention | `causal_output_0_0` |

Run one only through the public PaperLab interface:

```bash
uv run paperlab run transformer-attention --fixture public --implementation missing-mask
```

The expected process exit is `1`, with a normal receipt whose verdict is `FAIL` and reason code is `METRIC_MISMATCH`. Infrastructure failures use exit `2` instead.
