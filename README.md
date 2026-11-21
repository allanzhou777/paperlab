# PaperLab

PaperLab is a planned local learning-and-evidence tool for studying foundational AI papers deeply: active-recall questions, derivations, code traces, prediction before execution, bounded mechanism demonstrations, independent checks, limitations, and spaced revisits.

**Status:** Gates 0-3 are complete. PaperLab runs the frozen Transformer attention fixtures from a clean commit, rejects malformed or stale evidence, and proves that its oracle catches five realistic attention defects. The interactive learning loop is next.

The authoritative design, schemas, repository layout, milestones, trust boundary, and exact next task are in [PLAN.md](PLAN.md).
The implementation sequence and current gate status are in [BUILD_STEPS.md](BUILD_STEPS.md).

The first complete paper pack will be *Attention Is All You Need*, limited to independently checking scaled dot-product attention and causal masking. It will not claim to reproduce the paper's translation results or prove learner mastery.

Gate 0 freezes the catalog snapshot, first-paper claim, asymmetric public and challenge oracles, experiment contract, and black-box acceptance test. Gate 1 implements the smallest installed CLI and standard-library experiment that satisfy that contract. Gate 2 adds clean-state provenance, strict bounded JSON, run-ID binding, containment, hashes, and stable failure reasons. Gate 3 runs five committed mutants through that same public path and records why each fails. Gate 4 will add the active-learning session around this evidence engine.

Current command:

```bash
uv run paperlab run transformer-attention --fixture public
```
