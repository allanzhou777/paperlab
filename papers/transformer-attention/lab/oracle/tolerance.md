# Floating-point tolerance evidence

The reproduction contract currently uses an absolute tolerance of `1e-9`.

On 2026-11-21, the valid standard-library implementation ran against the frozen 3x3 challenge fixture on macOS ARM64 using the locally installed CPython interpreters below. The maximum absolute error across every committed challenge metric was calculated against `expected.json`.

| Interpreter | Maximum absolute error |
|---|---:|
| CPython 3.11.15 | 0 |
| CPython 3.12.13 | 0 |
| CPython 3.13.13 | 0 |
| CPython 3.14.5 | 0 |

This supports retaining `1e-9` on the measured machine; it does not justify tightening the tolerance. Linux measurement remains required before the final defense. Until then, `repro.toml` correctly labels the tolerance provisional.

The five committed mutants exceeded `1e-9` on the public fixture. Their first discriminating metrics and total failed comparisons were:

| Mutant | First discriminating metric | Failed comparisons |
|---|---|---:|
| `missing-scale` | `unmasked_output_0_0` | 6 |
| `wrong-softmax-axis` | `unmasked_output_0_0` | 7 |
| `wrong-product` | `unmasked_output_0_0` | 6 |
| `mask-after-softmax` | `causal_output_0_0` | 1 |
| `missing-mask` | `causal_output_0_0` | 3 |
