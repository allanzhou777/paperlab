# PaperLab

PaperLab is a local learning-and-evidence tool for studying foundational AI papers deeply: active-recall questions, derivations, code traces, prediction before execution, bounded mechanism demonstrations, independent checks, limitations, and spaced revisits.

**Status:** Gates 0-5 are complete. The first Transformer paper pack connects reviewed active recall to prediction, explicit approval, fresh valid execution, mutation challenge, reflection, export, and scheduled review. It includes a clean-tree offline defense command and pinned reference evidence.

The authoritative design, schemas, repository layout, milestones, trust boundary, and exact next task are in [PLAN.md](PLAN.md).
The implementation sequence and current gate status are in [BUILD_STEPS.md](BUILD_STEPS.md).

The first complete paper pack will be *Attention Is All You Need*, limited to independently checking scaled dot-product attention and causal masking. It will not claim to reproduce the paper's translation results or prove learner mastery.

Gate 0 freezes the catalog snapshot, first-paper claim, asymmetric public and challenge oracles, experiment contract, and black-box acceptance test. Gate 1 implements the smallest installed CLI and standard-library experiment that satisfy that contract. Gate 2 adds clean-state provenance, strict bounded JSON, run-ID binding, containment, hashes, and stable failure reasons. Gate 3 runs five committed mutants through that same public path and records why each fails. Gate 4 adds reviewed questions, delayed feedback, prediction, approval, persistence, reflection, export, and review scheduling. Gate 5 packages the claims, decision trace, limitations, reference receipts, and offline defense workflow.

## Setup and defense check

Install the pinned development environment once, while network access is available:

```bash
uv sync --frozen
```

Then, from a clean Git checkout, run the complete offline test and demonstration path:

```bash
./scripts/demo-check
```

The command prints the pinned commit, runs the full suite without dependency resolution or network access, and completes a three-question demo with one fresh valid PASS and one expected missing-mask rejection. The full 13-question workflow remains available through `paperlab study`.

Current command:

```bash
uv run paperlab run transformer-attention --fixture public
```

Start or resume an interactive study session:

```bash
uv run paperlab study transformer-attention
uv run paperlab study transformer-attention --resume SESSION_ID
uv run paperlab status transformer-attention
```

Replay the concise reviewed demonstration without representing it as evidence of human learning:

```bash
uv run paperlab demo transformer-attention
```

For presentation claims and boundaries, see [docs/DEFENSE.md](docs/DEFENSE.md), [docs/CLAIMS.md](docs/CLAIMS.md), and [LIMITATIONS.md](LIMITATIONS.md).
