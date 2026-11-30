# PaperLab live defense

## Setup before the presentation

```bash
uv sync --frozen
git status --short
./scripts/demo-check
```

Pin and submit the commit printed by `demo-check`. Keep these files open: `docs/CLAIMS.md`, both decision records, `LIMITATIONS.md`, the hand derivation, and one fresh valid and missing-mask receipt.

## Five-minute sequence

1. **Purpose and boundary (30 seconds).** PaperLab bridges broad paper summaries and executable understanding. It teaches one reviewed mechanism and produces evidence; it does not reproduce Transformer translation results or certify mastery.
2. **Real learner workflow (90 seconds).** Start the localhost server, open the Transformer Socratic quiz, answer the first diagnostic incorrectly, and show that PaperLab asks a narrower question without revealing the reviewed answer. Correct it, record confidence, and show the evidence map change.
3. **Known-state evidence fallback (90 seconds).** Run the reviewed replay. Point out the locked missing-mask prediction, valid PASS, expected challenge FAIL, and fresh receipt paths. This is the reproducible path if the live quiz is interrupted.
4. **Independent challenge (45 seconds).** Open the missing-mask receipt. Trace `causal_output_0_0` or `causal_future_weight_0_1` to the hand oracle and explain why the expected value was not computed by production code.
5. **Design decision and boundary (45 seconds).** Open `docs/decisions/03-deterministic-socratic-tutor.md`. Explain why the tutor does not call an LLM or claim to grade prose, then name the template-probe and self-assessment limitations.

## Standard course prompts

- **What proves the core claim?** A clean offline demo produces a valid PASS and missing-mask FAIL against separately derived literals.
- **Why is the challenge independent?** Expected matrices are committed from a written derivation; black-box tests never import the experiment or evaluator to calculate targets.
- **Show one controlled change.** The symmetric-to-asymmetric oracle redesign connects a hypothesis, mathematical counterexample, replacement diff, and mutation evidence.
- **Show one failure or fallback.** A nonzero process with good-looking output is rejected before collection; if the full study UI fails, the deterministic replay and receipts remain the fallback.
- **What does the tutor add?** It turns reviewed Q&A into a persisted learner-driven workflow: diagnostic, delayed feedback, bounded retry, confidence, self-assessment, and evidence by subskill.
- **Name one owned invariant.** A PASS can refer only to finite metrics bearing the current run ID from a successful committed pack-local process in a clean tree.

## Do not claim

- “We reproduced the Transformer paper.”
- “One epoch proves the result.”
- “The questions prove the learner understood it.”
- “This is Ilya Sutskever's authenticated list.”
- “The runner safely executes arbitrary repositories.”
