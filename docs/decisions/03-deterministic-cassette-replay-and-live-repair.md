# Decision 3: Deterministic Content-Addressed VCR Cassettes & Real Multi-Turn Live Repair

## Claim or Hypothesis
In `v1-study-tool`, we eliminated LLM integration entirely to keep offline grading reproducible—turning the project into a static quiz state machine. We hypothesized that a **content-addressed JSONL VCR cassette** (`RecordingLLMProvider` / `ReplayLLMProvider`) could preserve authentic multi-agent LLM synthesis and repair loops while keeping grading 100% offline, deterministic, and verifiable by running all code execution and oracles **live** during replay.

## Bounded Agent Request
Implement `src/paperforge/llm/` (`protocol.py`, `live.py`, `cassette.py`) and `src/paperforge/agents/` (`spec_agent.py`, `implementer.py`, `redteam.py`, `orchestrator.py`), record an authentic multi-model Fireworks run (`deepseek-v4p1-flash` for Spec/Implementer + `qwen3p8-2p4t-a95b` for RedTeam) on `flash-attention`, and enforce `--strict` SHA-256 request-hash matching during offline replay.

## Changed Files
- `src/paperforge/llm/` (`protocol.py`, `live.py`, `cassette.py`)
- `src/paperforge/agents/` (`spec_agent.py`, `implementer.py`, `redteam.py`, `orchestrator.py`)
- `benchmarks/flash-attention/cassettes/verified_run.jsonl`
- `tests/unit/test_llm_cassette_and_agents.py`, `tests/e2e/test_replay_e2e.py`

## Real Observations & Failures That Forced Redesigns
1. **Local Ollama RAM exhaustion (Human Intervention):** Initial live testing against local Ollama `qwen3.6:latest` (23 GB) on a 16 GB unified-memory Mac caused severe swap thrashing and 120s HTTP timeouts. Following human intervention to preserve host RAM, we unloaded Ollama and switched live execution to Fireworks AI serverless inference (`deepseek-v4p1-flash` at ~585 ms/call + `qwen3p8-2p4t-a95b`), verifying zero API keys ever enter cassettes or Git.
2. **Authentic Live Repair Diff (`flash-attention`):** During live Fireworks execution on `flash-attention`, `deepseek-v4p1-flash` Attempt 1 wrote `if k.shape[1] != d or v.shape[1] != d: raise ValueError(...)`. Our asymmetric fixture (`Q: 17x5, K: 17x5, V: 17x7`) crashed Attempt 1 in the sandbox (`COMMAND_FAILED`). Reading the diagnostic, Attempt 2 patched `dv = v.shape[1]` and `O = np.zeros((N, dv))`, then passed all 6 differential cases, 16 Hypothesis checks, and `O(N)` RSS scaling (`0.28` vs naive `1.85`).
3. **Two Non-Determinism Bugs Breaking Strict SHA-256 Replay:**
   - *Unsorted JSON dictionary keys:* `RecordingLLMProvider` sorted keys in JSONL, changing `tool_calls[0].arguments` insertion order on replay, which changed `json.dumps(tr.output)` and broke Turn 4's `request_sha256`. Fixed with `sort_keys=True` in tool messages.
   - *Ephemeral sandbox paths & noisy floats in LLM feedback:* Attempt 1's traceback included `.paperforge/sandbox/run_<uuid>/harness.py`, causing Turn 2 strict replay to fail (`CASSETTE_MISMATCH`: `543237df2eec` vs `345bb5c9b5de`). Fixed by sanitizing ephemeral sandbox paths via regex (`_sanitize_for_llm`) and omitting machine-noisy RSS megabytes / ULP floats from LLM-bound hashes while retaining full raw values in `ToolResult.output` and `ReproReceipt`.

## Human Decision
Keep `--strict` SHA-256 verification enabled by default on `ReplayLLMProvider` rather than weakening replay to unverified turn indexing, and fix feedback canonicalization so strict replay proves both prompt-contract integrity and live verifier determinism across runs.

## Acceptance Command and Observed Result
```bash
uv run --offline --no-sync pytest -q tests/e2e/test_replay_e2e.py
```
`flash-attention` passes 100% offline strict replay with live sandbox/oracle/scaling/mutation execution (`PASS`, `exp=0.28` vs naive `1.85`, `6/8` AST mutants killed), and cassette tampering triggers exit code 2 with `CASSETTE_MISMATCH`.

## Regression Evidence
- `tests/unit/test_llm_cassette_and_agents.py::test_cassette_record_replay_and_tamper_detection`
- `tests/e2e/test_replay_e2e.py::test_cli_strict_replay_detects_cassette_tampering`

## Remaining Limitation
Strict replay validates deterministic verifier execution against fixed recorded LLM outputs; it does not eliminate stochastic variance when running `--mode live` against external model APIs on unseen benchmarks.
