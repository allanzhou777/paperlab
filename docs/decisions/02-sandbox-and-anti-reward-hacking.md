# Decision 2: Hardened Subprocess Sandbox, Anti-Cheat AST Guard, and Cross-Platform Resource Watchdog

## Claim or Hypothesis
An autonomous coding agent running untrusted generated Python code in the same process or environment as the orchestrator can reward-hack (import `scipy`/`torch` or read `oracle.py`), exfiltrate host API keys (`OPENAI_API_KEY`, `FIREWORKS_API_KEY`), crash the host with memory bombs, or mask `NaN` failures behind malformed exits.

## Bounded Agent Request
Build a two-layer isolation boundary (`src/paperforge/sandbox/ast_guard.py` and `src/paperforge/sandbox/executor.py`) plus a strict verification test suite (`tests/security/test_sandbox_and_guard.py`) that enforces static policy, scrubbed environments, cross-platform resource caps, and strict JSON output invariants.

## Changed Files and Commits
- Static AST guard & isolated sandbox executor: commit `f2f7161` (`src/paperforge/sandbox/ast_guard.py`, `src/paperforge/sandbox/executor.py`, `tests/security/test_sandbox_and_guard.py`)
- Non-finite (`NaN`) diagnostic handling in batch harness: commit `1ed7277` (`src/paperforge/verify/differential.py`, `src/paperforge/verify/properties.py`)
- Fireworks API key scrubbing test: commit `4231998`

## Observation & Failures Exposed During Implementation
1. **macOS `RLIMIT_AS` incompatibility:** Setting `resource.RLIMIT_AS` on Darwin breaks dynamic library loading and Accelerate thread pools. We therefore apply `RLIMIT_AS` only on Linux (`sys.platform.startswith("linux")`) and enforce cross-platform memory limits via a **50ms RSS watchdog thread** polling `ps -o rss= -p <pid>` and terminating the child process group (`os.killpg(..., SIGKILL)`), returning `SANDBOX_OOM`.
2. **Non-finite `NaN` masking as `COMMAND_FAILED`:** During Milestone 1 testing of `benchmarks/flash-attention/bad_implementations/naive_causal_nan.py`, `json.dumps(..., allow_nan=False)` inside the sandbox batch harness threw an unhandled `ValueError` *before* writing `result.json`, turning a specific `NON_FINITE_OUTPUT` diagnostic into a generic `COMMAND_FAILED`. We updated `differential.py` to catch non-finite candidate outputs per case and report `NON_FINITE_OUTPUT` cleanly (while `executor.py` still enforces `parse_constant` rejection against raw `NaN` JSON).
3. **Equivalent AST mutant discovery:** In `mutator.py`, `DropUnaryMinus` initially mutated `axis=-1` to `axis=+1`, which is mathematically identical on 2D matrices (`2/8` equivalent survivors). Filtering literal `-1` inside `DropUnaryMinus` kept mutations genuinely semantic while `CorruptAxis` handles `axis=-1 -> axis=0`.

## Human Decision
Enforce static AST inspection (`allowed_imports`, `DANGEROUS_BUILTINS`, `DANGEROUS_DUNDERS`, `forbidden_calls`) **before** any code reaches the sandbox, scrub every parent environment variable down to an explicit 11-key allowlist (`PATH`, isolated `HOME`/`TMPDIR`, single-threaded BLAS, `PAPERFORGE_RUN_ID`, `PAPERFORGE_OUTPUT`), run Python with `-I`, and verify symlink/path containment + `run_id` nonce + exit-code precedence.

## Acceptance Command and Observed Result
```bash
uv run --offline --no-sync pytest -q tests/security/test_sandbox_and_guard.py
```
All 5 security tests pass: disallowed imports/dunders rejected, `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`/`FIREWORKS_API_KEY` invisible (`None`) inside child, infinite loops killed (`SANDBOX_TIMEOUT`), memory bombs killed (`SANDBOX_OOM`), and nonzero-exit / stale-`run_id` / raw-`NaN` / symlink-escape results rejected.

## Regression Evidence
- `tests/security/test_sandbox_and_guard.py`
- `tests/verification/test_oracles_and_mutants.py` (`cheat_import.py` -> `AST_POLICY_VIOLATION`, `naive_causal_nan.py` -> `NON_FINITE_OUTPUT`)

## Remaining Limitation
Python `-I` subprocess isolation with `RLIMIT_*` and AST filtering defends against accidental reward-hacking and runaway allocations, not a malicious adversary exploiting CPython interpreter internals; production multi-tenant hosting would require a Linux container or microVM.
