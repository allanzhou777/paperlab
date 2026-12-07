# PaperForge — Word-for-Word 10–15 Minute Spoken Demo Transcript

Target runtime: **12–13 minutes** (fits cleanly inside 10–15 minutes).  
Working directory: `/Users/allanzhou/Downloads/ut coursework/sem7/cs378 aswe/paperforge`

---

## Before Hitting Record (30 seconds)
1. Have `slides/paperforge-final.pdf` open in Preview / PDF viewer on Slide 1.
2. Have a clean Terminal open at `/Users/allanzhou/Downloads/ut coursework/sem7/cs378 aswe/paperforge`.
3. Have your editor open with `src/paperforge/sandbox/ast_guard.py`, `src/paperforge/sandbox/executor.py`, and `docs/decisions/` ready.
4. Keep a browser tab ready for `http://127.0.0.1:8000` (we'll start `paperforge serve` at 3:30).

---

## Part 1 (0:00 – 1:30): Opening & Why I Pivoted from `v1-study-tool` to `PaperForge`

**[SHOW]** `slides/paperforge-final.pdf` — **Slide 1**

**[SAY]**  
> "Hi Professor, thanks for letting me submit this updated project. After your feedback that my earlier PaperLab project was mainly a useful study tool rather than demonstrating real agentic software engineering, I tagged that original quiz app as `v1-study-tool` in git history and built **PaperForge**—a clean-slate multi-agent synthesis, sandboxing, and adversarial verification system focused deeply on **FlashAttention** (*Dao et al., 2022*)."

**[SHOW]** **Slide 2** (Architecture diagram)

**[SAY]**  
> "Here is the core idea. Instead of quizzing a user on static flashcards, PaperForge takes a research paper excerpt and a formal mechanism contract (`spec.toml`), and runs three distinct agent roles plus a human gate:
> 1. **`SpecAgent`** reads the paper excerpt and extracts the equations, invariants, and edge cases into a structured contract.
> 2. **Human Approval Gate** pauses execution so a human operator can inspect and approve or reject that contract before any code runs.
> 3. **`ImplementerAgent`** runs a bounded ReAct coding loop: it writes a real NumPy implementation of tiled online-softmax FlashAttention, executes it inside an isolated subprocess sandbox against our independent verifier, reads failure diagnostics, and iteratively patches its own code.
> 4. **`RedTeamAgent`**—running on a completely separate model family (`qwen3p8-2p4t-a95b`, whereas Spec and Implementer used `deepseek-v4p1-flash`) with zero access to the Implementer's chain of thought—tries to break the candidate using targeted edge-case probes and automated AST mutation testing. If RedTeam finds a failing counterexample, the orchestrator loops back into a targeted repair cycle."

---

## Part 2 (1:30 – 3:30): Reproducible Offline Defense Check (`./scripts/demo-check`)

**[SWITCH TO]** Terminal

**[RUN]**
```bash
./scripts/demo-check
```

**[SAY]** *(while it runs ~35 seconds)*  
> "Let's start from a completely clean Git checkout and run `./scripts/demo-check`, which is our single offline defense command. First, it pins and prints the exact commit SHA (`db66297...`) and verifies the working tree is clean.
>
> Step 1 runs `ruff` static linting. Step 2 runs all 15 `pytest` suites—that includes security tests for AST escapes, env-var secret scrubbing, infinite-loop timeouts, memory-bomb OOM kills, and symlink escapes; oracle discrimination tests; multi-agent cassette unit tests; UI server tests; and black-box CLI end-to-end tests.
>
> Step 3 runs `paperforge run flash-attention --mode replay --strict --yes --require-clean`. Notice what `--mode replay --strict` does: it **only** replays the recorded Fireworks LLM API replies from a content-addressed JSONL cassette—checking SHA-256 hashes of every prompt and tool schema so nothing can drift—while **every Python execution, Hypothesis property check, subprocess RSS scaling run, and AST mutation executes LIVE right now on my machine**."

**[POINT AT]** Terminal output when Steps 4 & 5 print:  
`Confirmed rejection: naive_quadratic.py -> exit=1, SCALING_VIOLATION`  
`Confirmed rejection: cheat_import.py -> exit=1, AST_POLICY_VIOLATION`

**[SAY]**  
> "And Steps 4 and 5 prove our checks aren't rubber stamps. Step 4 audits `naive_quadratic.py`—an implementation that computes exact `Q @ K.T` attention and passes all math tests—and rejects it with `SCALING_VIOLATION`. Step 5 audits `cheat_import.py`—which tries to import `os` and `scipy.special.softmax`—and rejects it pre-execution with `AST_POLICY_VIOLATION`."

---

## Part 3 (3:30 – 8:30): Agent Trace & Diff Workbench UI (`paperforge serve`)

**[RUN]**
```bash
uv run --offline --no-sync paperforge serve
```

**[OPEN]** `http://127.0.0.1:8000` in your browser

### 3A. Dashboard & Controls (3:40 – 4:15)
**[POINT AT]** The `flash-attention` hero card on `/`

**[SAY]**  
> "This is the zero-CDN, 100% offline Agent Trace & Diff Workbench. On the dashboard you see our `flash-attention` benchmark card showing `6 recorded LLM turns` in `verified_run.jsonl`, plus three execution modes:
> - **Run Offline Replay:** Replays the recorded Fireworks LLM turns offline while running the sandbox, Hypothesis fuzzer, peak-RSS scaling profiler, and AST mutator live.
> - **Human-Gated Replay:** Same pipeline, but pauses after `SpecAgent` so I can inspect and approve or reject the contract.
> - **Run Live (Fireworks):** Calls Fireworks (`deepseek-v4p1-flash` and `qwen3p8-2p4t-a95b`) in real time over HTTPS instead of reading the cassette.
> - And below that is **Audit Defect (.py)**, which runs our deterministic 4-layer verifier directly against deliberately broken or cheating `.py` files in `bad_implementations/`—no LLM involved—to demonstrate that each discriminator works."

### 3B. Live Offline Replay & Run Inspector (4:15 – 6:45)
**[CLICK]** **Run Offline Replay** (takes ~6 seconds, redirects to `/runs/<run_id>`)

**[POINT AT]** The DAG Timeline at the top of `/runs/<run_id>`

**[SAY]**  
> "Look at the multi-agent DAG timeline. Step 0 is `SpecAgent` (`deepseek-v4p1-flash`). Step 1 is `human_gate`. Step 2 is `ImplementerAgent` Attempt 1—notice it is outlined in **red** because it failed inside the sandbox! Step 3 is Attempt 2—**green**, it repaired the bug and passed! Steps 4 through 7 are `RedTeamAgent` running on `Qwen 3.8 Max` (`qwen3p8-2p4t-a95b`)."

**[POINT AT]** The **Empirical Peak-RSS Memory Scaling** SVG chart

**[SAY]**  
> "Here is the verification graph—and importantly, this graph is **not** generated or plotted by the LLM. Our verification harness spawns a fresh child sandbox process for each sequence length `N = 1024, 2048, 3072, 4096`, measures real `ru_maxrss` memory deltas, and compares the agent's implementation against a naive `O(N^2)` baseline. You can see the red `O(N^2)` line exploding to **~442 MB** (exponent `1.85`), while the agent's tiled online-softmax FlashAttention stays flat around **9.6 MB** (exponent `0.25`–`0.29`), well below our `35 MB` cap."

**[SCROLL TO]** **Repair Diffs & Final Synthesized Implementation**

**[SAY]**  
> "Scrolling down to Step 3's unified diff, this is an **authentic live repair** recorded from `deepseek-v4p1-flash`. On Attempt 1, the model assumed `v.shape[1] == d`. When our asymmetric differential fixture passed `Q` and `K` with `d=5` and `V` with `dv=7`, Attempt 1 crashed with `COMMAND_FAILED: ValueError`. The model read the sandbox traceback, introduced `dv = v.shape[1]`, updated the output accumulators from `(N, d)` to `(N, dv)`, and passed on Attempt 2."

**[SCROLL TO]** **Automated AST Mutation Kill Matrix**

**[SAY]**  
> "Next is our Automated AST Mutation Kill Matrix. Instead of relying only on hand-written test cases, `mutator.py` parses the LLM's final passing code into an AST and injects semantic bugs—mutating `/ sqrt(d)` to `* sqrt(d)` (`DivToMult`), flipping causal `<` to `>=` (`FlipCompareOp`), corrupting `axis=-1` to `axis=0` (`CorruptAxis`)—and runs each mutant through the sandboxed oracle. Here `6/8 (75%)` are killed, proving our oracle detects real bugs in the synthesized code."

**[SCROLL TO]** **Live Custom Adversarial Probe**  
**[ENTER]** `N = 37`, `d = 5`, `dv = 9`, `block_size = 7`, `logit_scale = 250`, `causal = true`  
**[CLICK]** **Run Live Probe in Sandbox**

**[SAY]**  
> "And right here in the browser, you can throw any custom corner case at the synthesized code—say prime sequence length 37, block size 7, asymmetric `dv=9`, causal masking, and `logit_scale=250`—and execute it live inside the sandbox against the isolated float64 dense oracle. It passes with `max_abs_err` near `1e-14`."

### 3C. Human-in-the-Loop Gate & Defect Audits (6:45 – 8:30)
**[CLICK]** `PaperForge` logo in top-left to return to `/`  
**[CLICK]** **Human-Gated Replay**

**[SAY]**  
> "Let's test the Human Approval Gate. `SpecAgent` has extracted the summary, complexity claim (`O(N)`), key equations, and edge cases, and paused execution. If I click **Reject Contract**, it immediately aborts before `ImplementerAgent` ever runs and emits an auditable `HUMAN_REJECTED` receipt."

**[CLICK]** **Reject Contract (Abort Run)** → point out `FAIL` / `HUMAN_REJECTED`, then click `PaperForge` logo to return to `/`.

**[SELECT]** `naive_quadratic.py` in the dropdown → **[CLICK]** **Audit Defect (.py)**

**[SAY]**  
> "Now let's run **Audit Defect** on `naive_quadratic.py`. This is pre-written cheating code that computes exact `(q @ k.T) / sqrt(d)`. Look at the result: it **passed** all 6 differential checks and all 16 Hypothesis fuzz checks, yet **FAILED** with `SCALING_VIOLATION`—spiking to `442.5 MB` (`exponent=1.85`) on the scaling chart. That is why differential testing alone is insufficient for FlashAttention."

**[CLICK]** Back → select `cheat_import.py` → **[CLICK]** **Audit Defect (.py)**

**[SAY]**  
> "And if we audit `cheat_import.py`, which tries `import os` and `from scipy.special import softmax`, our static AST guard blocks it **before it even enters the sandbox** with `AST_POLICY_VIOLATION`."

---

## Part 4 (8:30 – 10:15): Under the Hood — Sandbox, Security & Optional Live Run

**[SWITCH TO]** Editor (`src/paperforge/sandbox/ast_guard.py` and `src/paperforge/sandbox/executor.py`)

**[SAY]**  
> "Let me briefly show how we isolate untrusted LLM code in `sandbox/`.
> - In `ast_guard.py`, we whitelist only `numpy`, `math`, `typing`, and `__future__`, and reject `eval`, `exec`, `open`, `getattr`, and dunder escapes like `__subclasses__` or `__globals__` statically.
> - In `executor.py`, we spawn `python -I` in an ephemeral directory with `start_new_session=True`, scrub the entire environment down to 11 safe variables so host secrets like `FIREWORKS_API_KEY` or `OPENAI_API_KEY` are `None` inside the child, enforce `RLIMIT_CPU`, `RLIMIT_FSIZE`, and `RLIMIT_NOFILE` (`RLIMIT_AS` on Linux), and run a 50ms RSS watchdog thread that `SIGKILL`s the process group on OOM. We also check path/symlink containment, verify a fresh `run_id` nonce, reject `NaN`/`Infinity` in JSON, and never allow a nonzero exit code to pass."

*(Optional if you have 60 seconds and want to show real-time Fireworks API calls:)*
**[SAY]**  
> "I can also run the exact same pipeline completely live against Fireworks (`--mode live`)—which uses `deepseek-v4p1-flash` and `qwen3p8-2p4t-a95b` in real time—just by clicking **Run Live (Fireworks)** on the dashboard or running `paperforge run flash-attention --mode live --yes` in the terminal."

---

## Part 5 (10:15 – 12:30): Real Engineering Loops, Bugs Caught & Honest Boundaries

**[SWITCH TO]** `slides/paperforge-final.pdf` **Slides 3, 5, and 6** (or `docs/decisions/`)

**[SAY]**  
> "Finally, let me highlight three real engineering decisions and bugs we caught while building this—all documented in `docs/decisions/`:
> 1. **Slide 3 (`01-empirical-rss-scaling-vs-tracemalloc.md`):** We originally considered Python's `tracemalloc` to measure memory, but `tracemalloc` misses NumPy's C `malloc` allocations, and `ru_maxrss` latches monotonically within a process. Switching to fresh child subprocesses per `N` (normalizing macOS bytes vs. Linux kilobytes) gave us the clean `9.8 MB` vs `442.5 MB` separation.
> 2. **Slide 5 (`02` & `03` decision records):** Our own tests caught two subtle bugs:
>    - First, `naive_causal_nan.py`—which reproduces the real FlashAttention-1 Algorithm 1 `-inf - (-inf) = NaN` bug on masked causal tiles—initially crashed `json.dumps(..., allow_nan=False)` inside the harness and reported generic `COMMAND_FAILED` instead of `NON_FINITE_OUTPUT`. We added a per-case `__non_finite__` marker in `differential.py` while keeping strict JSON rejection in `executor.py`.
>    - Second, strict SHA-256 cassette replay caught non-determinism in our own agent loop: Attempt 1's traceback leaked `.paperforge/sandbox/run_<uuid>/` into LLM message history, and JSON dict keys weren't sorted. We added `_sanitize_for_llm()` and `sort_keys=True` on LLM-bound feedback while keeping full telemetry in `ReproReceipt`.
> 3. **Slide 6 (`LIMITATIONS.md`):** To state honest boundaries clearly: we verify mathematical equivalence, extreme-logit stability, and CPU NumPy `O(N)` host RSS scaling—we do **not** compile CUDA/Triton SRAM kernels or claim GPU speedup. And our subprocess + AST guard stops accidental reward-hacking and secret leakage, whereas multi-tenant hostile code would need a Linux container/microVM.
>
> Everything is pinned cleanly at commit `db66297` in `github.com/allanzhou777/paperlab`, indexed in `SUBMISSION.md`, `docs/CLAIMS.md`, and `docs/WRITEUP.md`. Thank you!"
