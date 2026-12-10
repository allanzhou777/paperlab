# PaperForge — CS378 ASWE Final Project Writeup

## 1. Identity, Claim & Reproduction

- **Project:** PaperForge (`paperlab` v2) — Autonomous Paper-to-Code Synthesis, Sandboxed Repair & Adversarial Verification Engine
- **Student:** Allan Zhou (`az9896`, Solo)
- **Repository:** <https://github.com/allanzhou777/paperlab> (prior v1 quiz baseline preserved at tag `v1-study-tool`, commit `6309146`)
- **Code & Deck Baseline:** Core PaperForge implementation at `8cd8df051062c66dec5d7a2f02704e9bc6a89ef8`; slides at [slides/paperforge-final.pdf](../slides/paperforge-final.pdf) and [slides/paperforge-final.pptx](../slides/paperforge-final.pptx)
- **Prerequisites:** Python `>=3.12`, `uv >=0.12`
- **Core Falsifiable Claim:**
  > Given the *FlashAttention* (*Dao et al., 2022*) excerpt and mechanism contract (`benchmarks/flash-attention/spec.toml`), PaperForge orchestrates `SpecAgent → Human Gate → ImplementerAgent → Independent RedTeamAgent` to synthesize and repair a tiled online-softmax NumPy implementation inside an isolated subprocess sandbox, passes four independent verification layers (float64 dense + causal-perturbation oracle, 16 Hypothesis property checks, fresh-subprocess `O(N)` peak-RSS scaling, and automated AST mutation testing), and rejects mathematically exact `O(N^2)` cheats (`SCALING_VIOLATION`), disallowed imports (`AST_POLICY_VIOLATION`), and causal `-inf - (-inf) = NaN` defects (`NON_FINITE_OUTPUT`)—replaying 100% offline under strict SHA-256 cassette verification while executing all sandbox code and oracles live.

### Shortest Safe Setup & Reproduction Path

```bash
# One-time setup (requires network once for pinned wheels in uv.lock):
uv sync --frozen

# Complete offline defense suite from a clean Git checkout:
./scripts/demo-check

# Interactive local Agent Trace & Diff Workbench (http://127.0.0.1:8000):
uv run --offline --no-sync paperforge serve
```

Expected `./scripts/demo-check` outcome: `ruff check .` passes, **15/15** `pytest` tests pass, strict offline FlashAttention replay prints `VERDICT: PASS` (`exp ≈ 0.28`, `delta@4096 ≈ 9.6 MB` vs. naive `exp ≈ 1.85`, `delta@4096 ≈ 442.7 MB`; `6/8` AST mutants killed), `naive_quadratic.py` exits `1` with `SCALING_VIOLATION`, and `cheat_import.py` exits `1` with `AST_POLICY_VIOLATION`.

---

## 2. Architecture, State Boundaries, Dependencies & Ownership

### Major Components (`src/paperforge/`)

| Module | Owned Responsibility & Key Invariant |
|---|---|
| `sandbox/ast_guard.py` | Static pre-execution AST gate: enforces `allowed_imports` (`numpy`, `math`, `typing`, `__future__`), blocks `eval`/`exec`/`open`/dunder escapes, and rejects disallowed library shortcuts (`scipy`, `torch`, `os`, `subprocess`). |
| `sandbox/executor.py` | Isolated `python -I` subprocess runner (`start_new_session=True`), scrubbed 11-var env (zero API keys), `RLIMIT_CPU`/`RLIMIT_FSIZE`/`RLIMIT_NOFILE` (`RLIMIT_AS` on Linux), 50ms RSS OOM watchdog, symlink/path containment, `run_id` nonce verification, and strict non-finite JSON rejection. |
| `verify/` (`differential.py`, `properties.py`, `scaling.py`, `mutator.py`, `probes.py`, `receipt.py`) | Four independent verification layers isolated from sandboxed code (`benchmarks/flash-attention/oracle.py` is never imported inside the sandbox). Emits provenance-bound `receipt.json` and `receipt.md`. |
| `llm/` (`protocol.py`, `live.py`, `cassette.py`) | Swappable `LLMProvider` seam supporting live Fireworks/OpenAI/Anthropic/Ollama adapters and content-addressed JSONL VCR cassettes (`RecordingLLMProvider` / `ReplayLLMProvider` with `--strict` SHA-256 request verification). |
| `agents/` (`spec_agent.py`, `implementer.py`, `redteam.py`, `orchestrator.py`, `state.py`) | Multi-agent loop enforcing `BudgetConfig` (`max_steps`, `max_tokens`, `max_wall_seconds`), Human Approval Gate, Implementer unified repair diffs, and independent Red-Team probing → targeted `repair` cycle. |
| `ui/` (`server.py`, `templates.py`) | Zero-CDN stdlib `http.server` Agent Trace & Diff Workbench rendering phase DAGs, dual-curve RSS SVG plots, colored diffs, AST kill matrices, Human Spec Gate, defect audits, and live custom sandbox probes (`/api/probe`). |

### State & Trust Boundaries

| Location | Trust / Persistence Boundary |
|---|---|
| `benchmarks/flash-attention/{spec.toml,paper_excerpt.md,oracle.py}` | Committed human-owned contract and isolated ground-truth oracle; read only by trusted parent verifier. |
| `benchmarks/flash-attention/cassettes/verified_run.jsonl` | Committed live-recorded LLM turn log (6 turns); zero secrets (`git grep` checked), verified turn-by-turn via `request_sha256`. |
| `.env` (gitignored) | Optional local Fireworks API key for `--mode live`; stripped from child sandbox environments (`test_sandbox_scrubs_host_environment_secrets`). |
| `.paperforge/sandbox/run_<uuid>/` | Ephemeral untrusted execution directory; deleted immediately after run unless retained for inspection. |
| `.paperforge/runs/<run_id>/` | Local ignored receipts (`trajectory.json`, `candidate.py`, `receipt.json`, `receipt.md`). |

### Dependencies, External Services & Human vs. Agent Attribution

- **Lineage from `v1-study-tool`:** Retained only git clean-tree provenance, `run_id` freshness binding, strict JSON checking, and claim/limitation indexing concepts. All `src/paperlab/`, quiz UI, and v1 study packs were replaced.
- **Pinned libraries (`pyproject.toml` / `uv.lock`):** `numpy>=2.0`, `hypothesis>=6.100`, `pydantic>=2.9`, `httpx>=0.27`, `rich>=13.9`, `pytest>=8.3`, `ruff>=0.9`.
- **External service (live recording only):** Fireworks AI serverless inference (`accounts/fireworks/models/deepseek-v4p1-flash` for `SpecAgent`/`ImplementerAgent`; `accounts/fireworks/models/qwen3p8-2p4t-a95b` for `RedTeamAgent`). Not called during offline replay or grading.
- **Human vs. Agent roles:** The human author defined `spec.toml`, the isolated float64 dense oracle (`oracle.py`), AST security rules, RSS scaling thresholds, and negative defect implementations, and reviewed diffs, tests, and control decisions. Agents extracted the spec checklist, synthesized/repaired `flash_attention` (`deepseek-v4p1-flash`), and executed independent adversarial probes (`qwen3p8-2p4t-a95b`).

---

## 3. Decision-to-Evidence Account

### Decision 1 — Empirical Subprocess Peak-RSS Scaling vs. `tracemalloc`
- **Choice & alternative:** Chose fresh child-subprocess OS `ru_maxrss` measurement across `N ∈ [1024, 2048, 3072, 4096]` (`d=32`, `block_size=64`) over Python's in-process `tracemalloc` or single-process `ru_maxrss`.
- **Implementation & files (`8cd8df0`):** `src/paperforge/verify/scaling.py` (`run_scaling_check`, `_measure_series`, `_fit_exponent`), `benchmarks/flash-attention/spec.toml`, and `benchmarks/flash-attention/bad_implementations/naive_quadratic.py`.
- **Evidence & observed result:** `tracemalloc` missed NumPy's C `malloc` buffers, and single-process `ru_maxrss` latched monotonically at the largest prior allocation. Fresh subprocesses (normalizing Darwin bytes vs. Linux KiB) separated tiled FlashAttention (`exponent = 0.25–0.29`, `delta@4096 = 9.6–9.8 MB`) from exact `O(N^2)` attention (`exponent = 1.85–1.86`, `delta@4096 = 442.5–442.7 MB`)—a ~45× separation.
- **Acceptance command & artifacts:**
  ```bash
  uv run --offline --no-sync paperforge audit flash-attention benchmarks/flash-attention/bad_implementations/naive_quadratic.py --no-mutations
  ```
  Returns exit code `1` with `SCALING_VIOLATION`. Full record: [decisions/01-empirical-rss-scaling-vs-tracemalloc.md](decisions/01-empirical-rss-scaling-vs-tracemalloc.md) and [reports/reference/flash-attention-naive-rejected.json](../reports/reference/flash-attention-naive-rejected.json).

### Decision 2 — Strict SHA-256 VCR Cassettes & Multi-Model Red-Teaming
- **Choice & alternative:** Chose content-addressed JSONL cassettes (`--strict` prompt/schema SHA-256 verification) wrapping live Fireworks runs (`deepseek-v4p1-flash` + `qwen3p8-2p4t-a95b`) instead of deleting LLM integration (`v1-study-tool`) or requiring live API calls during grading.
- **Implementation & files (`8cd8df0`):** `src/paperforge/llm/cassette.py` (`CassetteSession`, `RecordingLLMProvider`, `ReplayLLMProvider`), `src/paperforge/agents/{implementer,redteam,orchestrator}.py`, `benchmarks/flash-attention/cassettes/verified_run.jsonl`.
- **Evidence & observed result:** Live Fireworks execution produced a genuine 2-attempt repair: `deepseek-v4p1-flash` Attempt 1 assumed `v.shape[1] == d` and crashed (`COMMAND_FAILED`) on our asymmetric `dv=7` fixture; Attempt 2 read the traceback, patched `dv = v.shape[1]` and `O = np.zeros((N, dv))`, passed all checks, and survived 11 `qwen3p8-2p4t-a95b` Red-Team probes + `6/8` AST mutations. Tampering with `request_sha256` immediately aborts with `CASSETTE_MISMATCH` (exit `2`).
- **Acceptance command & artifacts:**
  ```bash
  uv run --offline --no-sync pytest -q tests/e2e/test_replay_e2e.py
  ```
  Full record: [decisions/03-deterministic-cassette-replay-and-live-repair.md](decisions/03-deterministic-cassette-replay-and-live-repair.md) and [reports/reference/flash-attention-valid.json](../reports/reference/flash-attention-valid.json).

### Claim-to-Evidence Quick Index

| Claim | Primary Command | Committed Artifact |
|---|---|---|
| Clean-tree offline multi-agent synthesis & repair passes | `uv run --offline --no-sync paperforge run flash-attention --mode replay --strict --yes --require-clean` | `benchmarks/flash-attention/cassettes/verified_run.jsonl`, `reports/reference/flash-attention-valid.json` |
| Mathematical & Hypothesis checks + AST mutator | `uv run --offline --no-sync pytest -q tests/verification/` | `benchmarks/flash-attention/oracle.py`, `src/paperforge/verify/mutator.py` |
| Quadratic `O(N^2)` cheat rejected despite passing math | `uv run --offline --no-sync paperforge audit flash-attention benchmarks/flash-attention/bad_implementations/naive_quadratic.py --no-mutations` | `src/paperforge/verify/scaling.py`, `reports/reference/flash-attention-naive-rejected.json` |
| AST guard, secret scrubbing, OOM/timeout & symlink defenses | `uv run --offline --no-sync pytest -q tests/security/` | `src/paperforge/sandbox/{ast_guard,executor}.py`, `tests/security/test_sandbox_and_guard.py` |
| Offline Workbench UI, SVG chart, Human Gate & live probe | `uv run --offline --no-sync pytest -q tests/unit/test_ui_server.py` | `src/paperforge/ui/{server,templates}.py` |

---

## 4. Debugging Stories

### Bug A — Non-Finite `NaN` Masked as Generic `COMMAND_FAILED`
- **Symptom:** Running `benchmarks/flash-attention/bad_implementations/naive_causal_nan.py` (the classic FlashAttention-1 Algorithm 1 `-inf - (-inf) = NaN` bug on fully masked upper causal tiles) exited with generic `COMMAND_FAILED` instead of `NON_FINITE_OUTPUT`.
- **Root cause:** `BATCH_HARNESS_TEMPLATE` in `src/paperforge/verify/differential.py` called `json.dumps(payload, allow_nan=False)` once at the end, throwing `ValueError` before `result.json` was written.
- **Fix & check:** Guarded per-case JSON serialization in `differential.py` to emit `{"__non_finite__": True}` markers while preserving `executor.py`'s `parse_constant` rejection as a second defense layer. Verified in `tests/verification/test_oracles_and_mutants.py` and `tests/e2e/test_replay_e2e.py`.

### Bug B — Ephemeral Sandbox Paths & Key Ordering Breaking Strict Replay
- **Symptom:** Immediately after recording live Fireworks FlashAttention runs, `--mode replay --strict` failed on Turn 2 (`CASSETTE_MISMATCH`: `543237df2eec` vs. `345bb5c9b5de`), and earlier unit tests failed on Turn 4 (`82ac06ce21e6` vs. `7234149e8b3c`).
- **Root cause:** Two non-deterministic leaks entered LLM-bound message hashes: (1) Attempt 1's traceback included the ephemeral `.paperforge/sandbox/run_<uuid>/harness.py` directory, and (2) `RecordingLLMProvider` sorted JSON keys in the cassette while `redteam.py` / `implementer.py` formatted tool messages with unsorted keys (`indent=2`).
- **Fix & check:** Added `_sanitize_for_llm()` path normalization (`SANDBOX_PATH_RE` / `TMP_SANDBOX_RE`) and `sort_keys=True` in `agents/implementer.py` and `agents/redteam.py` while keeping raw unstripped diagnostics in `ToolResult.output` and `ReproReceipt`. Verified by `tests/e2e/test_replay_e2e.py::test_cli_offline_strict_replay_flash_attention`.

*(Related macOS sandbox fix in [decisions/02-sandbox-and-anti-reward-hacking.md](decisions/02-sandbox-and-anti-reward-hacking.md): `RLIMIT_AS` breaks Darwin dyld/Accelerate pools, so `sandbox/executor.py` gates `RLIMIT_AS` to Linux and uses a 50ms RSS watchdog thread on macOS.)*

---

## 5. Scope Changes, Real Failures & Honest Limitations

### Recorded Scope & Infrastructure Pivots
1. **Study tool (`v1-study-tool`) → Focused `PaperForge` FlashAttention engine:** After Milestone 0–4 exploration, we removed the v1 quiz app (`src/paperlab/`) and consolidated from three shallow examples down to one deeply verified FlashAttention mechanism so every defense claim ties directly to audited code and tests.
2. **Local Ollama (`qwen3.6:latest`, 23 GB) → Fireworks serverless + VCR cassettes:** Live testing `qwen3.6:latest` on a 16 GB unified-memory Mac caused severe swap pressure and 120s HTTP timeouts (`LLM_TIMEOUT`). We unloaded Ollama completely and switched live synthesis to Fireworks (`deepseek-v4p1-flash` ~585 ms/call + `qwen3p8-2p4t-a95b`), preserving offline reproducibility via `--mode replay --strict`.

### Honest Boundaries & Unsupported Cases ([LIMITATIONS.md](../LIMITATIONS.md))
- **CPU NumPy memory ≠ GPU SRAM throughput:** PaperForge verifies mathematical equivalence, causal invariance, extreme-logit stability, and host `O(N)` peak-RSS scaling. It does **not** compile CUDA/Triton kernels, measure GPU HBM/SRAM bandwidth, or train full Transformer models.
- **Process sandbox ≠ hardware VM/container:** `python -I` + `ast_guard.py` + `RLIMIT_*` + 50ms RSS watchdog stops accidental reward-hacking, API-key leakage, and memory bombs, not deliberate zero-day CPython interpreter exploits.
- **Replay determinism ≠ live model variance:** Strict replay proves deterministic verifier execution on recorded turns, not identical turn counts across unseen live LLM samples.
- **Next concrete experiment:** Swap `sandbox/executor.py` onto a rootless Linux Docker/seccomp backend and add an automated backward-pass `gradcheck` oracle for tiled FlashAttention recomputation.
