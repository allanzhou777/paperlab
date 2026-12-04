# PaperLab

PaperLab is a local study notebook for learning foundational AI papers through reviewed questions, predictions, and small executable reproductions. The evidence runner supports that learning loop by checking each reproduction against independent expected values and known-bad variants.

**Status:** Gates 0-5 are complete. Four paper packs connect reviewed active recall to prediction, explicit approval, fresh valid execution, mutation challenge, reflection, export, and scheduled review. A deliberately plain localhost interface adds a deterministic Socratic quiz over the same reviewed material.

The authoritative design, schemas, repository layout, milestones, trust boundary, and exact next task are in [PLAN.md](PLAN.md).
The implementation sequence and current gate status are in [BUILD_STEPS.md](BUILD_STEPS.md).

The project verifies bounded mechanisms rather than headline training results:

| Pack | Checked mechanism | Deliberate challenge |
|---|---|---|
| *Attention Is All You Need* | scaled dot-product attention and causal masking | missing causal mask |
| *Neural Machine Translation by Jointly Learning to Align and Translate* | additive alignment and context construction | uniform alignment |
| *Deep Residual Learning for Image Recognition* | identity-shortcut residual block | missing shortcut |
| *Neural Turing Machines* | content/location addressing and memory read | no sharpening |

Gate 0 freezes the catalog snapshot, first-paper claim, asymmetric public and challenge oracles, experiment contract, and black-box acceptance test. Gate 1 implements the smallest installed CLI and standard-library experiment that satisfy that contract. Gate 2 adds clean-state provenance, strict bounded JSON, run-ID binding, containment, hashes, and stable failure reasons. Gate 3 runs five committed mutants through that same public path and records why each fails. Gate 4 adds reviewed questions, delayed feedback, prediction, approval, persistence, reflection, export, and review scheduling. Gate 5 packages the claims, decision trace, limitations, reference receipts, and offline defense workflow.

## Setup and defense check

Requirements: Python 3.11 or newer and uv 0.12 or newer. Install the pinned
development environment once, while network access is available:

```bash
uv sync --frozen
```

Then, from a clean Git checkout, run the complete offline test and demonstration path:

```bash
./scripts/demo-check
```

The command prints the pinned commit, runs the full suite without dependency resolution or network access, and completes a three-question Transformer demo with one fresh valid PASS and one expected missing-mask rejection. The suite also executes the public and challenge fixtures for all four packs.

## Plain localhost interface

From a clean checkout, start the standard-library web server:

```bash
uv run paperlab serve
```

Open <http://127.0.0.1:8000>. The Transformer card offers two short prediction labs:

- **Open 128 → 256 prediction lab:** inspect the exact committed Python program, identify
  what it measures, predict the storage multiplier before execution, run the two local
  allocations, and compare the prediction with the measured result. The reviewed answer
  and observed ratio remain hidden until the run.
- **Open causal masking prediction lab:** inspect a two-token experiment, predict the first
  token's output, then compare its attention weights and output with the mask on and off.

Every paper also has two longer paths:

- **Start varied Socratic quiz:** answer a balanced 12-question selection from the paper's
  bank, prioritized toward questions seen less often, record confidence, retry a narrower
  objective check without seeing the answer, compare prose to a reviewed answer, and
  inspect a strict evidence map. Transformer formula questions render the equation inline
  with authored LaTeX and an exact PDF page/equation citation.
- **Run reviewed replay:** execute the fixed known-state presentation path and bounded
  mechanism check.

The server binds to localhost by default, has no JavaScript framework, makes no network
requests, and stores generated sessions and receipts only under ignored `.paperlab/`
state. Every web submission is written into its resumable session and an append-only
local answer log; the homepage lists recent sessions. This data survives server restarts
but is intentionally not pushed to GitHub or backed up automatically.

PaperLab is a bounded, deterministic workflow agent rather than a generative LLM agent:
it owns the learning state, chooses the next allowed transition, withholds feedback,
runs registered experiment tools, validates their structured output, and records evidence.
It adapts four interaction ideas from Jane Street's Socratic Tutor skill, but does not
import or execute that skill; the state machine, persistence, UI, experiments, and checks
are PaperLab code. It does not currently generate new questions or semantically grade
free-form answers.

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

Replace `transformer-attention` with `bahdanau-attention`, `resnet-residual`, or `neural-turing-machine` to run another pack.

## Reuse and contribution boundary

PaperLab has no runtime dependencies: the CLI, HTTP interface, tutor and study state
machines, contract loader, bounded runner, strict collector, evaluator, receipts, four
experiments, fixtures, mutations, and tests are project code. Python 3.11+ standard-library
modules are reused at runtime. `uv`, Hatchling, pytest 8, and Ruff 0.9 are pinned
development/build tools in `pyproject.toml` and `uv.lock`. The tutor interaction pattern
adapts a pinned MIT-licensed Jane Street source; the exact revision, license, reused ideas,
and contribution boundary are recorded in [THIRD_PARTY.md](THIRD_PARTY.md). Scientific
equations and claims are credited in each pack's `SOURCES.md`; PaperLab does not
redistribute paper PDFs or original training code. Agent assistance supported planning
and implementation, while the committed oracles, tests, decisions, and accepted scope
define the human-reviewed evidence boundary.

For presentation claims and boundaries, see [docs/DEFENSE.md](docs/DEFENSE.md), [docs/CLAIMS.md](docs/CLAIMS.md), and [LIMITATIONS.md](LIMITATIONS.md).
The submission manifest and final slide files are in [SUBMISSION.md](SUBMISSION.md)
and [slides/](slides/).
