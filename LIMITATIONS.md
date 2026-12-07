# Project Limitations & Honest Boundaries

## Scientific & Algorithmic Scope

- **CPU NumPy memory vs. GPU SRAM throughput:** `PaperForge` verifies mathematical equivalence, causal invariance, numerical stability under extreme logits, and host peak-RSS scaling (`O(N)` vs `O(N^2)`) in Python/NumPy. It does **not** compile CUDA/Triton kernels, measure GPU HBM/SRAM bandwidth, or reproduce end-to-end LLM training throughput.
- **Single deep mechanism scope:** This submission focuses strictly on **FlashAttention** (`flash-attention`: tiled online softmax with causal masking) so every invariant, scaling boundary, and mutation check is deeply verified rather than spread thinly across shallow demos.
- **Finite test coverage:** Deterministic fixtures, 16 Hypothesis property draws, and custom Red-Team probes falsify buggy implementations effectively, but cannot formally prove correctness across all floating-point inputs.
- **AST mutation equivalence:** `mutator.py` generates up to 8 targeted semantic mutations per candidate. Defensive clamp branches that only fire on degenerate inputs not hit by deterministic fixtures can yield surviving mutants (`6/8 = 75%`).

## Security & Isolation Boundaries

- **Subprocess sandbox vs. OS VM/container:** `sandbox/executor.py` isolates untrusted LLM code via `python -I`, scrubbed allowlisted environment variables (no API keys), `RLIMIT_CPU`/`RLIMIT_FSIZE`/`RLIMIT_NOFILE` (plus `RLIMIT_AS` on Linux), a 50ms RSS watchdog (`SIGKILL` to process group), path containment, and static `ast_guard.py` import/builtin blocking. This stops accidental reward-hacking, infinite loops, memory bombs, and env secret leakage, **but it is not a kernel-level VM/seccomp/Docker boundary** against a deliberately hostile Python interpreter exploit.
- **Localhost UI:** `paperforge serve` binds to `127.0.0.1` by default without authentication and is intended solely for single-user local inspection and demo defense.

## Agentic Replay & LLM Provider Scope

- **Cassette replay vs. live variance:** `--mode replay --strict` replays recorded live Fireworks LLM turns deterministically while executing all sandbox checks, Hypothesis fuzzing, peak-RSS scaling, and AST mutations live. Passing replay proves verifier integrity and trajectory determinism for those recorded turns, not that a fresh live LLM call will converge in the exact same turn count on every seed.
- **Setup vs. offline defense:** Initial `uv sync` requires network access to install pinned wheels. Once synced, `./scripts/demo-check` and `paperforge serve` run 100% offline.
