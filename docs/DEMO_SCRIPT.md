# PaperForge — 10–15 Minute Video Demo & Live Defense Script

Use this guide when recording your 10–15 minute screen-share walkthrough for your professor. Every command runs directly from `/Users/allanzhou/Downloads/ut coursework/sem7/cs378 aswe/paperforge`.

---

## Pre-Recording Setup (1 min before hitting Record)
1. Open **Terminal** at `/Users/allanzhou/Downloads/ut coursework/sem7/cs378 aswe/paperforge`.
2. Verify clean state: `git status --short` (prints nothing).
3. Have **VS Code / Editor** open with 3 tabs ready:
   - `docs/CLAIMS.md`
   - `docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md`
   - `docs/decisions/03-deterministic-cassette-replay-and-live-repair.md`
4. Keep your browser ready at `http://127.0.0.1:8000` (after starting `paperforge serve` in Segment 3).

---

## Segment 1 (0:00 – 1:30): Why We Pivoted from PaperLab `v1-study-tool` → PaperForge
- Acknowledge the feedback directly: *"PaperLab v1 was a useful study notebook, but 45% of its code was a deterministic quiz UI, and it didn't exercise real agentic software engineering."*
- Introduce **PaperForge**: a multi-agent synthesis, sandboxed repair, and adversarial verification engine focused deeply on **FlashAttention** (*Dao et al., 2022*).
- Show the Mermaid diagram in `README.md`: `SpecAgent` → `Human Approval Gate` → `ImplementerAgent` (ReAct repair loop in an isolated sandbox) → `Independent RedTeamAgent` (a completely separate model family that never sees Implementer's reasoning) → `4-Layer Independent Verifier` + `ReproReceipt`.

---

## Segment 2 (1:30 – 3:30): Reproducible Offline Defense Check (`./scripts/demo-check`)
```bash
./scripts/demo-check
```
**Point out while it runs (~25s):**
1. Prints pinned commit SHA and verifies `Working tree: CLEAN`.
2. Runs `ruff check .` and full `pytest` suite (security escape tests, oracle/mutant tests, cassette unit tests, UI integration tests, and e2e CLI replay tests).
3. Runs `paperforge run flash-attention --mode replay --strict --yes --require-clean`:
   - **Replay only freezes the LLM tokens via SHA-256-verified JSONL cassettes; all Python execution, Hypothesis fuzzing, peak-RSS scaling, and AST mutations run LIVE.**
4. Runs the **two negative discriminators**:
   - `naive_quadratic.py` (exact `Q @ K.T` math!) → rejected with `SCALING_VIOLATION`.
   - `cheat_import.py` (`import os`, `scipy.special.softmax`) → rejected pre-execution with `AST_POLICY_VIOLATION`.

---

## Segment 3 (3:30 – 8:30): Agent Trace & Diff Workbench Tour (`paperforge serve`)
```bash
uv run --offline --no-sync paperforge serve
```
Open <http://127.0.0.1:8000>.

1. **Offline Replay + Live Inspector (`flash-attention`) (3:45 – 6:30):**
   - Click **Run Offline Replay** (~6s) → opens `/runs/<run_id>`.
   - **DAG Timeline:** Point out `SpecAgent (deepseek-v4p1-flash)` → `human_gate` → `implementer` (Step 2 FAIL → Step 3 PASS) → `redteam` (Steps 4–7 on `Qwen 3.8 Max`).
   - **Empirical Peak-RSS SVG Chart:** Highlight the dual-curve gap: Naive `O(N^2)` spikes to **~442 MB (`exponent ≈ 1.85`)** at `N=4096`, while the agent's tiled online-softmax FlashAttention stays flat at **~9.6 MB (`exponent ≈ 0.28`)**.
   - **Unified Repair Diff:** Scroll to Step 3's colored diff showing the **authentic live LLM bug & fix**: Attempt 1 assumed `v.shape[1] == d`, crashed in the sandbox on the asymmetric `dv=7` fixture (`COMMAND_FAILED`), and Attempt 2 patched `dv = v.shape[1]`.
   - **AST Mutation Kill Matrix:** Show the auto-generated semantic mutants (`DivToMult`, `FlipCompareOp`, `SubToAdd`, `CorruptAxis`) and how the oracle kills them (`6/8`).
   - **Live Custom Adversarial Probe:** Enter `N=37, d=5, dv=9, block_size=7, logit_scale=250, causal=true` and click **Run Live Probe in Sandbox** to run the candidate against the isolated oracle live!
2. **Human-in-the-Loop Gate & Defect Audits (6:30 – 8:30):**
   - Return to `/`. Click **Human-Gated Replay** → show the extracted equations & edge cases paused for human approval → click **Reject Contract** to show `HUMAN_REJECTED` receipt (or **Approve** to execute).
   - Select `naive_quadratic.py` in the defect dropdown and click **Audit Defect (.py)** → show that it **passes all differential & Hypothesis checks** yet **fails `SCALING_VIOLATION`** with the red `O(N^2)` curve!

---

## Segment 4 (8:30 – 10:30): Live Fireworks Multi-Model Run & Sandbox Code Walkthrough
*(With `.env` present in the repo, click **Run Live (Fireworks)** on the dashboard or run in Terminal:)*
```bash
uv run paperforge run flash-attention --mode live --provider fireworks \
  --model accounts/fireworks/models/deepseek-v4p1-flash \
  --redteam-model accounts/fireworks/models/qwen3p8-2p4t-a95b --yes
```
Briefly show `src/paperforge/sandbox/ast_guard.py` and `src/paperforge/sandbox/executor.py`: explain env scrubbing (proven zero `FIREWORKS_API_KEY` leakage), `python -I`, `RLIMIT_*`, and the 50ms RSS watchdog.

---

## Segment 5 (10:30 – 13:00): Real Control Loops, Bugs Caught & Honest Boundaries
Walk through `docs/decisions/` and `LIMITATIONS.md`:
1. **Why we rejected `tracemalloc` (`01-empirical-rss-scaling-vs-tracemalloc.md`):** NumPy allocates in C, so `tracemalloc` misses it; fresh-subprocess `ru_maxrss` normalized by platform catches quadratic attention cheats cleanly.
2. **Strict VCR Replay Canonicalization (`03-deterministic-cassette-replay-and-live-repair.md`):** How `--strict` SHA-256 replay caught unsorted JSON tool arguments and ephemeral `/sandbox/run_<uuid>/` traceback paths inside LLM messages.
3. **Honest Boundaries (`LIMITATIONS.md`):** CPU NumPy `O(N)` memory ≠ CUDA SRAM speedups; subprocess + AST guard ≠ microVM/container isolation.
