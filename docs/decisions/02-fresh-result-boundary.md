# Decision 2: make run identity part of the evidence boundary

## Claim or hypothesis

A successful process plus a plausible `metrics.json` is not enough evidence: an old file, output from a failed process, malformed JSON, or a path outside the run can otherwise be mistaken for the current observation.

## Bounded agent request

Implement a trusted local runner and collector that create a unique run, require a clean Git state, bind output to the current run ID, prioritize timeout/nonzero exit over output, contain paths, parse strict finite JSON, and emit provenance hashes and stable failure reasons.

## Prewritten acceptance cases

- Dirty repository
- Pre-existing run directory
- Timeout
- Nonzero exit after writing good-looking metrics
- Missing result and mismatched run ID
- Duplicate JSON keys, `NaN`, booleans, unknown fields, and oversized output
- Path traversal and symlink escape

## Observation

The focused fault suite passed after the Gate 2 implementation. The public CLI also continued to pass the frozen public and challenge attention contracts from a clean commit. A failed process is rejected as `COMMAND_FAILED` before its plausible result is considered.

## Human decision

Accept the strict single-process, committed-pack boundary. Keep arbitrary repositories, shell strings, remote scripts, inherited secrets management, process-tree sandboxing, and GPU orchestration out of scope rather than making an unsupported security claim.

## Changed files and commit

- Gate 2 implementation: commit `42b7d11`
- `src/paperlab/{provenance,runner,collector,receipt}.py`
- `tests/unit/test_{provenance,runner_failures,collector}.py`

## Acceptance command and result

```bash
uv run --offline --no-sync pytest -q \
  tests/unit/test_provenance.py \
  tests/unit/test_runner_failures.py \
  tests/unit/test_collector.py
```

Expected: all adversarial cases pass by observing the declared rejection reason.

## Regression evidence

The full `./scripts/demo-check` suite reruns these cases before the live workflow.

## Remaining limitation

PaperLab executes trusted committed Python in the user's environment. Timeout controls the immediate child process; this is not a sandbox for hostile code or arbitrary descendants.
