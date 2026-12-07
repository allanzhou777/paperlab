# PaperForge — CS378 ASWE Final Project Writeup

## 1. Identity & Reproduction
- **Project:** PaperForge (`paperlab` v2) — Autonomous Paper-to-Code Synthesis, Sandboxed Repair & Adversarial Verification Engine
- **Student:** Allan Zhou (`az9896`, Solo)
- **Repository:** <https://github.com/allanzhou777/paperlab> (v1 preserved at tag `v1-study-tool`)
- **Pinned Commit:** Printed by `./scripts/demo-check` and recorded in `SUBMISSION.md`
- **Shortest Safe Reproduction Path (100% offline after `uv sync --frozen`):**
  ```bash
  ./scripts/demo-check
  uv run --offline --no-sync paperforge serve
  ```

## 2. What We Contributed & Architecture
- **Clean-slate architectural pivot from PaperLab `v1-study-tool`:** Replaced the deterministic quiz UI with a real multi-agent synthesis, sandboxing, and adversarial verification engine targeting **FlashAttention** (*Dao et al., 2022*).
- **Core Owned Components:**
  - `src/paperforge/sandbox/` (`ast_guard.py`, `executor.py`): Static anti-reward-hacking AST filter + isolated `python -I` subprocess runner with scrubbed env, `RLIMIT_*`, 50ms RSS watchdog, and strict JSON/nonce checks.
  - `src/paperforge/verify/` (`differential.py`, `properties.py`, `scaling.py`, `mutator.py`, `probes.py`, `receipt.py`): Four independent verification layers isolated from sandboxed code.
  - `src/paperforge/llm/` (`protocol.py`, `live.py`, `cassette.py`) & `src/paperforge/agents/` (`spec_agent.py`, `implementer.py`, `redteam.py`, `orchestrator.py`): Swappable live/VCR provider seam orchestrating `SpecAgent → Human Gate → ImplementerAgent → RedTeamAgent → Repair → ReproReceipt`.
  - `src/paperforge/ui/` (`server.py`, `templates.py`): Offline localhost Agent Trace & Diff Workbench with dual-curve RSS scaling SVG and live custom adversarial probing.

## 3. Decision 1 — Empirical Subprocess Peak-RSS Scaling vs. `tracemalloc`
- **Choice & Alternative:** Chose fresh child-subprocess peak `ru_maxrss` regression across `N ∈ [1024, 2048, 3072, 4096]` over Python's in-process `tracemalloc`.
- **Change & Observation:** `tracemalloc` misses NumPy C allocations, and in-process `ru_maxrss` is monotonically latched across sizes. Fresh per-`N` sandbox runs (with Darwin bytes vs. Linux KiB normalization) separated tiled FlashAttention (`exponent ≈ 0.28`, `delta@4096 ≈ 9.6 MB`) from exact `O(N^2)` naive attention (`exponent ≈ 1.85`, `delta@4096 ≈ 442.5 MB`).
- **Response & Evidence:** Kept empirical RSS scaling as a first-class gate (`SCALING_VIOLATION`). Verified by `reports/reference/flash-attention-naive-rejected.json` and [docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md](decisions/01-empirical-rss-scaling-vs-tracemalloc.md).

## 4. Decision 2 — Deterministic Content-Addressed VCR Cassettes & Multi-Model Red-Teaming
- **Choice & Alternative:** Chose content-addressed JSONL cassettes (`--strict` SHA-256 request verification) wrapping live Fireworks runs (`deepseek-v4p1-flash` + `qwen3p8-2p4t-a95b`) instead of cutting LLMs completely (`v1-study-tool`) or relying on flaky live network calls during grading.
- **Change & Observation:** During live FlashAttention synthesis, `deepseek-v4p1-flash` Attempt 1 failed inside the sandbox (`COMMAND_FAILED`: assumed `v.shape[1] == d`) and patched it cleanly on Attempt 2 (`dv = v.shape[1]`), while `qwen3p8-2p4t-a95b` executed 11 adversarial probes and AST mutation checks. Initial `--strict` replay caught two real non-determinism bugs: unsorted JSON argument keys and ephemeral `.paperforge/sandbox/run_<uuid>/` traceback paths inside LLM messages.
- **Response & Evidence:** Canonicalized tool messages (`sort_keys=True` + `_sanitize_for_llm`) while keeping full telemetry in `ReproReceipt`. Verified by `tests/e2e/test_replay_e2e.py` and [docs/decisions/03-deterministic-cassette-replay-and-live-repair.md](decisions/03-deterministic-cassette-replay-and-live-repair.md).

## 5. Debugging Story — Non-Finite `NaN` Masking & Ephemeral Sandbox Path Drift
- **Symptom:** Testing `benchmarks/flash-attention/bad_implementations/naive_causal_nan.py` (which reproduces the FlashAttention-1 Algorithm 1 `-inf - (-inf) = NaN` bug on masked causal tiles) returned `COMMAND_FAILED` instead of `NON_FINITE_OUTPUT`.
- **Cause:** `BATCH_HARNESS_TEMPLATE` called `json.dumps(payload, allow_nan=False)` *before* writing `result.json`, crashing the child process with `ValueError` instead of reporting structured per-case `NON_FINITE_OUTPUT` diagnostics.
- **Fix & Result:** Added per-case `allow_nan=False` serialization guard in `src/paperforge/verify/differential.py` (marking `__non_finite__` while preserving `executor.py`'s strict JSON parser defense). Verified in `tests/verification/test_oracles_and_mutants.py` and `tests/e2e/test_replay_e2e.py`.

## 6. What Remains (Honest Boundaries)
- **Unsupported Workload:** CPU NumPy peak RSS does not verify CUDA/Triton SRAM kernel throughput or end-to-end GPU training convergence (`LIMITATIONS.md`).
- **Security Boundary:** Python `-I` + AST guard + `RLIMIT_*` is an anti-cheat/resource sandbox, not a container/microVM against adversarial CPython interpreter exploits.
- **Next Experiment:** Add a Linux Docker/seccomp backend behind `sandbox/executor.py` and a PyTorch Triton-emulator benchmark with automated backward-pass `gradcheck`.
