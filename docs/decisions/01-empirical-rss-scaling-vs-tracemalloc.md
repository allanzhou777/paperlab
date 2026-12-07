# Decision 1: Empirical Subprocess Peak-RSS Scaling vs. Python `tracemalloc`

## Claim or Hypothesis
A coding agent implementing FlashAttention can cheat by computing exact dense attention `(Q @ K.T) / sqrt(d)` and ignoring `block_size`. Such an implementation passes every mathematical differential check, Hypothesis property test, and AST import check. We must reject `O(N^2)` implementations empirically. Initially, Python's built-in `tracemalloc` appeared to be the lightest way to measure peak memory inside a test process.

## Bounded Agent Request
Design and calibrate a cross-platform memory-scaling check in `src/paperforge/verify/scaling.py` and `benchmarks/flash-attention/spec.toml` that accepts tiled `O(N)` FlashAttention and rejects `benchmarks/flash-attention/bad_implementations/naive_quadratic.py` with `SCALING_VIOLATION` under a clean separation margin.

## Changed Files and Commits
- Benchmark scaling contract & naive cheat fixture: commit `1ed7277` (`benchmarks/flash-attention/spec.toml`, `benchmarks/flash-attention/bad_implementations/naive_quadratic.py`)
- Subprocess peak-RSS profiler: commit `1ed7277` (`src/paperforge/verify/scaling.py`)
- Acceptance & CLI audit tests: commits `1ed7277`, `4231998` (`tests/verification/test_oracles_and_mutants.py`, `tests/e2e/test_replay_e2e.py`)

## Observation & Rejected Approach
1. **`tracemalloc` misses NumPy C allocations:** NumPy allocates `ndarray` buffers directly via C `malloc` / Accelerate rather than Python's `PyMem_*` allocator, so `tracemalloc.get_traced_memory()` under-reports large `N x N` matrices and cannot reliably distinguish `O(N^2)` from `O(N)`.
2. **Process-reuse RSS monotonicity:** Because `ru_maxrss` is a process lifetime high-water mark, running multiple `N` values inside one Python process hides smaller `N` measurements behind earlier spikes and leaks heap fragmentation across runs.
3. **Darwin vs. Linux unit mismatch:** `resource.getrusage(resource.RUSAGE_SELF).ru_maxrss` returns **bytes** on macOS (`sys.platform == "darwin"`) and **kilobytes** on Linux.

## Human Decision
Reject `tracemalloc` and in-process benchmarking. Spawn a **fresh isolated child sandbox process** for each sequence length `N in [1024, 2048, 3072, 4096]` (`d = 32`, `block_size = 64`), normalize `ru_maxrss` by platform (`darwin` bytes vs Linux KiB), subtract post-import baseline RSS, and fit the log-log scaling exponent `alpha` (`max_scaling_exponent = 1.25`, `max_peak_delta_mb_at_max_n = 35.0`).

## Acceptance Command and Observed Result
```bash
uv run --offline --no-sync paperforge audit flash-attention benchmarks/flash-attention/bad_implementations/naive_quadratic.py --no-mutations
```
- **Naive `O(N^2)` (`naive_quadratic.py`):** Passes all 6 differential cases and 16 Hypothesis property cases, then **FAILS** with `SCALING_VIOLATION` (`exponent = 1.85`, `delta@4096 = 442.4 MB` in `reports/reference/flash-attention-naive-rejected.json`).
- **Agent-synthesized FlashAttention:** **PASSES** (`exponent = 0.27`, `delta@4096 = 9.6 MB` in `reports/reference/flash-attention-valid.json`).

## Regression Evidence
- `tests/verification/test_oracles_and_mutants.py::test_flash_attention_bad_implementations_fail_for_expected_reasons`
- `tests/e2e/test_replay_e2e.py::test_cli_audit_rejects_naive_quadratic_and_cheat_import`

## Remaining Limitation
Host RSS measurement on CPU verifies algorithmic `O(N)` memory scaling of NumPy arrays, not GPU HBM/SRAM tiling bandwidth or CUDA kernel wall-clock speedup.
