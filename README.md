# PaperForge (`paperlab` v2)

**Autonomous Paper-to-Code Synthesis, Sandboxed Iterative Repair, and Adversarial Verification Engine**

`PaperForge` replaces the earlier `v1-study-tool` quiz notebook with a full multi-agent software engineering system focused on **FlashAttention** (*Dao et al., 2022*). Given the paper excerpt and formal mechanism contract, it orchestrates an LLM **SpecAgent**, a **Human-in-the-Loop Contract Gate**, a bounded ReAct **ImplementerAgent**, and an **Independent RedTeamAgent** (a separate model family with zero shared reasoning context) to synthesize, repair, and adversarially verify a tiled online-softmax implementation inside an isolated subprocess sandbox.

## Architecture

```mermaid
flowchart LR
    P["FlashAttention Excerpt + spec.toml"] --> S["SpecAgent (deepseek-v4p1-flash)"]
    S --> H{"Human Approval Gate"}
    H -- Reject --> R0["ReproReceipt: HUMAN_REJECTED"]
    H -- Approve --> I["ImplementerAgent (ReAct Repair Loop)"]
    I -- "write_and_verify(code)" --> G["AST Anti-Cheat Guard"]
    G --> SB["Isolated Sandbox (-I, scrubbed env, RLIMIT, 50ms RSS watchdog)"]
    SB --> V["Independent 4-Layer Verifier"]
    V -- "FAIL (diff / props / scaling)" --> I
    V -- PASS --> RT["RedTeamAgent (qwen3p8-2p4t-a95b)"]
    RT -- "BREAK counterexample" --> RP["Repair Cycle"]
    RP --> V
    RT -- PASS --> M["AST Semantic Mutator + ReproReceipt"]
```

## Key Capabilities

1. **Multi-Agent Runtime with Hard Budgets (`src/paperforge/agents/`)**
   - `SpecAgent` extracts equations, edge cases, and complexity claims into a human-reviewable contract.
   - `ImplementerAgent` iteratively writes and repairs `flash_attention(...)` from live sandbox diagnostics, recording unified code diffs across attempts under strict step, token, and wall-clock budgets.
   - `RedTeamAgent` inspects only the contract and candidate code (never Implementer's reasoning) and invokes `probe_adversarial_case` and `run_ast_mutation_audit`.
2. **Hardened Sandbox & Anti-Reward-Hacking (`src/paperforge/sandbox/`)**
   - `ast_guard.py` statically rejects disallowed imports (`scipy`, `torch`, `os`, `subprocess`), dangerous builtins (`eval`, `exec`, `open`), dunder escapes, and forbidden shortcuts before execution.
   - `executor.py` runs `python -I` in an ephemeral directory with scrubbed env vars (zero host API keys), `RLIMIT_CPU`/`RLIMIT_FSIZE`/`RLIMIT_NOFILE` (`RLIMIT_AS` on Linux), a 50ms RSS watchdog (`SIGKILL` to process group), symlink/path containment, `run_id` nonce verification, and strict non-finite JSON rejection.
3. **Four Independent Verification Layers (`src/paperforge/verify/`)**
   - **Differential & Causal Perturbation Oracle:** Float64 dense reference + future-key/value perturbation invariance (`K[j], V[j]` for `j > i` cannot leak into `O[i]`).
   - **Hypothesis Property Fuzzing:** Randomized non-divisible `N`, `dv != d`, extreme logits (`±50x`), and arbitrary `block_size`.
   - **Empirical Peak-RSS Memory Scaling:** Fresh child subprocesses across `N ∈ [1024, 2048, 3072, 4096]` proving tiled FlashAttention scales `O(N)` (`exp ≈ 0.28`, `9.6 MB`) while rejecting exact `O(N^2)` naive shortcuts (`exp ≈ 1.85`, `442.5 MB`) with `SCALING_VIOLATION`.
   - **Automated AST Mutation Auditor:** Mutates candidate ASTs (`DivToMult`, `FlipCompareOp`, `SubToAdd`, `CorruptAxis`, `DropUnaryMinus`) and measures oracle kill rate (`6/8` killed).
4. **Content-Addressed VCR Cassettes (`src/paperforge/llm/cassette.py`)**
   - `--mode replay --strict` replays authentic recorded Fireworks turns offline while enforcing SHA-256 request-hash integrity and executing every sandbox run, fuzzer, RSS scaling check, and AST mutant **live**.
5. **Offline Agent Trace & Diff Workbench (`src/paperforge/ui/`)**
   - Standard-library HTTP workbench (`paperforge serve`) rendering multi-agent DAG timelines, unified repair diffs, dual-curve `O(N)` vs `O(N^2)` SVG memory charts, AST mutation matrices, interactive Human Spec Gates, defect audits (`bad_implementations/*.py`), and live sandboxed custom adversarial probes.

## Quickstart & CS378 Defense Check

Requires Python 3.12+ and `uv`. Install pinned dependencies once while online:

```bash
uv sync --frozen
```

Run the complete offline verification and defense suite from a clean Git checkout:

```bash
./scripts/demo-check
```

Launch the local Agent Trace & Diff Workbench UI:

```bash
uv run --offline --no-sync paperforge serve
# Open http://127.0.0.1:8000
```

Run a live multi-agent synthesis pass with Fireworks (optional, requires `FIREWORKS_API_KEY` in env or `.env`):

```bash
uv run paperforge run flash-attention --mode live --provider fireworks \
  --model accounts/fireworks/models/deepseek-v4p1-flash \
  --redteam-model accounts/fireworks/models/qwen3p8-2p4t-a95b --yes
```

## CS378 ASWE Evidence Index

- Submission manifest & slides: [SUBMISSION.md](SUBMISSION.md), [slides/paperforge-final.pdf](slides/paperforge-final.pdf)
- Claims matrix: [docs/CLAIMS.md](docs/CLAIMS.md)
- Decision 1 (RSS scaling vs `tracemalloc`): [01-empirical-rss-scaling-vs-tracemalloc.md](docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md)
- Decision 2 (Sandbox & anti-cheat guard): [02-sandbox-and-anti-reward-hacking.md](docs/decisions/02-sandbox-and-anti-reward-hacking.md)
- Decision 3 (Strict VCR cassettes & live repair): [03-deterministic-cassette-replay-and-live-repair.md](docs/decisions/03-deterministic-cassette-replay-and-live-repair.md)
- Project writeup: [docs/WRITEUP.md](docs/WRITEUP.md)
- 10–15 minute demo recording guide: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
- Reference receipts: [reports/reference/](reports/reference/)
- Honest limitations & attribution: [LIMITATIONS.md](LIMITATIONS.md), [THIRD_PARTY.md](THIRD_PARTY.md)
