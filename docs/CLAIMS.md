# Claim-to-evidence index

The graded commit is the commit printed by `./scripts/demo-check`. Paths and commands below are evaluated from that commit.

| Claim | Independent or executable evidence | Command |
|---|---|---|
| PaperLab presents a reviewed learning workflow before execution. | `papers/transformer-attention/study/questions.json`; `tests/acceptance/test_study_replay.py` checks delayed prediction feedback, approval, reflection, export, and completion. | `uv run --offline --no-sync paperlab demo transformer-attention` |
| The localhost tutor asks one question at a time and withholds an objective answer for one narrower retry. | `src/paperlab/tutor.py`; `tests/unit/test_tutor.py` covers retry, diagnostic mapping, strict levels, and full completion; `tests/unit/test_web.py` checks non-revelation in HTML. | `uv run --offline --no-sync pytest -q tests/unit/test_tutor.py tests/unit/test_web.py` |
| The valid implementation agrees with separately committed attention literals on public and challenge inputs. | `lab/oracle/derivation.md`, `expected.json`, and black-box `test_transformer_attention_cli.py`; production code is not imported to compute expectations. | `uv run --offline --no-sync pytest -q tests/acceptance/test_transformer_attention_cli.py` |
| The oracle can reject plausible wrong attention implementations. | Five committed mutants and `test_attention_mutants.py`; each returns a normal `METRIC_MISMATCH` receipt. | `uv run --offline --no-sync pytest -q tests/acceptance/test_attention_mutants.py` |
| A PASS is tied to a fresh successful run rather than stale or malformed output. | Collector, runner, and provenance fault tests cover dirty state, stale IDs, timeout, failed-process precedence, strict JSON, traversal, and symlink escape. | `uv run --offline --no-sync pytest -q tests/unit/test_collector.py tests/unit/test_runner_failures.py tests/unit/test_provenance.py` |
| The defense workflow survives without network access after setup. | `scripts/demo-check` invokes both the full suite and public demo with `uv --offline --no-sync`. | `./scripts/demo-check` |
| The project does not claim to reproduce Transformer translation results or measure mastery. | `papers/transformer-attention/LIMITATIONS.md`, top-level `LIMITATIONS.md`, receipts, study guide, and reviewed question `evidence-12`. | Open the limitations during the defense. |
| The pack contract generalizes beyond scaled dot-product attention. | Three additional packs cover additive attention, residual addition, and differentiable memory addressing; `test_additional_papers.py` executes valid and mutated implementations through the same public CLI. | `uv run --offline --no-sync pytest -q tests/acceptance/test_additional_papers.py` |
| The borrowed tutor pattern and project contribution boundary are explicit. | `THIRD_PARTY.md` pins the Jane Street revision and MIT license; `docs/decisions/03-deterministic-socratic-tutor.md` records alternatives and the deterministic choice. | Open both files during the contribution slide. |

## Current reference evidence

`reports/reference/` contains receipts captured from the pinned Gate 5 implementation. Each receipt records its commit, command arguments, input and implementation hashes, observations, tolerances, and verdict.
