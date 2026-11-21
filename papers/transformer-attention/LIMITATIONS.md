# Transformer attention pack limitations

- The lab checks one attention equation and causal masking on two tiny fixed inputs. It does not reproduce translation quality, optimization, multi-head behavior, positional encoding, or end-to-end training.
- Finite examples can disprove some incorrect implementations but cannot prove correctness for every input.
- Expected values are ordinary double-precision literals. The contract's `1e-9` tolerance is provisional and must be justified or revised from measurements on supported macOS and Linux Python versions before the defense.
- The challenge input is committed for auditability, so it is held back from implementation design rather than secret from the final implementation author.
- The future runner executes trusted committed local code and is not a sandbox.
- Completing the study workflow will not establish learner mastery; free-form explanations remain self-assessed.
