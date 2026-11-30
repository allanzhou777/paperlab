# PaperLab Build Steps

This checklist is the execution view of [PLAN.md](PLAN.md). Finish each gate before starting the next; each gate should be one small reviewable commit.

## Gate 0 - Claim and oracle (complete)

- [x] Create the Python 3.11+ `uv` project with no runtime dependencies.
- [x] Snapshot the 26 visible Aman resources from 2026-11-20 without claiming they are Sutskever's authenticated list.
- [x] Record the dependency-aware curriculum separately from catalog order.
- [x] Freeze the Transformer paper identity, supported claim, non-claims, and sources.
- [x] Freeze asymmetric 2x2 public and 3x3 challenge fixtures.
- [x] Show the independent arithmetic and literal expected metrics.
- [x] Freeze the trusted-script reproduction contract.
- [x] Add contract tests and a black-box acceptance test.
- [x] Confirm that contract tests pass and the only acceptance failure is the intentionally missing CLI.

Exit evidence: another person can audit every expected value without importing production code.

## Gate 1 - Smallest vertical slice (complete)

- [x] Add `src/paperlab/` and the `paperlab` console entry point.
- [x] Parse and validate `paper.toml`, `repro.toml`, fixtures, and expected metrics.
- [x] Implement the standard-library attention experiment behind the frozen argument interface.
- [x] Implement one absolute-tolerance evaluator.
- [x] Emit canonical `receipt.json`; render `receipt.md` from that record.
- [x] Make the Gate 0 black-box test pass for public and challenge fixtures.
- [x] Add one deliberately wrong expected value and prove it fails.

Exit: valid public/challenge runs pass through the installed CLI; an incorrect literal fails.

## Gate 2 - Freshness and failure integrity (complete)

- [x] Create unique run directories under ignored `.paperlab/runs/`.
- [x] Require a clean Git tree and record commit/runtime provenance.
- [x] Bind output to the current run ID and reject pre-existing output.
- [x] Enforce path containment after symlink resolution.
- [x] Enforce timeout and nonzero-exit precedence over plausible output.
- [x] Strictly parse size-limited JSON; reject duplicate keys, booleans, unknown fields, `NaN`, and infinities.
- [x] Hash contract, fixture, script, result, and logs; emit stable failure reason codes.

Exit: every infrastructure fault fails for its declared reason, especially stale output and good-looking output from a failed process.

## Gate 3 - Domain mutations (complete)

- [x] Add missing-scale, wrong-softmax-axis, wrong-product, mask-after-softmax, and missing-mask mutants.
- [x] Run every mutant only through the public CLI and frozen oracle.
- [x] Record which metric discriminates each mutation.
- [x] Retain the provisional tolerance after macOS measurements; make no unsupported Linux claim or tolerance change.

Exit: valid code passes and every realistic attention mutant is rejected for the expected reason.

## Gate 4 - Learning loop (complete)

- [x] Add 13 reviewed questions covering motivation, Equation 1, masking, architecture, evidence, and limitations.
- [x] Implement persisted states from orientation through reflection.
- [x] Require prediction before execution and explicit contract approval.
- [x] Delay answer reveal until response or skip; retain answers and review outcomes.
- [x] Auto-check only frozen objective answers; use structured self-review for prose.
- [x] Add resume, export, misconception log, and review queue.
- [x] Add a reviewed replay transcript that demonstrates the workflow without claiming a person learned.

Exit: an interrupted session resumes correctly and deterministic replay traverses every state.

## Gate 5 - Control and defense (complete)

- [x] Preserve the attention-oracle and fresh-result decision records.
- [x] Record the real asymmetric-oracle redesign rather than manufacturing a correction.
- [x] Add `docs/CLAIMS.md`, final `LIMITATIONS.md`, reference receipts, setup instructions, and `scripts/demo-check`.
- [x] Prove offline execution after setup from a clean pinned commit.
- [x] Package the defense path: concise study replay, prediction, approval, valid PASS, expected mutant rejection, decision trace, trust boundary, and unsupported case.

Exit: the offline suite passes and the demo exits zero only after one fresh valid PASS and one expected invalid rejection.

## Post-course expansion

Expansion completed after Gate 5:

1. [x] Pressure-test the abstraction with additive-attention, residual-block, and differentiable-memory packs.
2. [x] Add a minimal localhost interface over the same reviewed demo path.
3. [ ] Add pack-authoring lint, prerequisite navigation, and prediction-versus-receipt views.
4. [ ] Consider optional non-authoritative LLM follow-ups only after real learner use.
5. [ ] Continue versioned catalog snapshots rather than rewriting old provenance.

Still excluded: arbitrary repository execution, shell commands, automatic scientific thresholds, free-form mastery grading, mandatory hosted models, PDF scraping, GPU orchestration, and a web UI.
