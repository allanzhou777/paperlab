# Final Project Submission

- **Project:** PaperForge (`paperlab` v2)
- **Student:** Allan Zhou
- **UT EID:** az9896
- **Team:** Solo
- **Repository:** <https://github.com/allanzhou777/paperlab> (v1 preserved at tag `v1-study-tool`)
- **Code commit described by slides:** `8cd8df051062c66dec5d7a2f02704e9bc6a89ef8`
- **Slide PDF:** [slides/paperforge-final.pdf](slides/paperforge-final.pdf)
- **Editable slides with speaker notes:** [slides/paperforge-final.pptx](slides/paperforge-final.pptx)

## Known-State Verification

Requirements: Python 3.12+ and `uv`. Install pinned dependencies once while online:

```bash
uv sync --frozen
```

Run the complete offline defense check from a clean Git checkout:

```bash
./scripts/demo-check
```

Expected result: `ruff check .` passes, 15 pytest checks pass, strict offline FlashAttention replay returns `VERDICT: PASS` (`exp ≈ 0.28` vs. naive `exp ≈ 1.85`, `6/8` AST mutants killed), `naive_quadratic.py` is rejected with `SCALING_VIOLATION`, and `cheat_import.py` is rejected with `AST_POLICY_VIOLATION`.

## Local Agent Trace & Diff Workbench

```bash
uv run --offline --no-sync paperforge serve
```

Open <http://127.0.0.1:8000>.

## Evidence Index

- [docs/CLAIMS.md](docs/CLAIMS.md) — Claim-to-evidence trace matrix
- [docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md](docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md) — Decision 1
- [docs/decisions/02-sandbox-and-anti-reward-hacking.md](docs/decisions/02-sandbox-and-anti-reward-hacking.md) — Sandbox & debugging story (`NaN` masking + macOS watchdog)
- [docs/decisions/03-deterministic-cassette-replay-and-live-repair.md](docs/decisions/03-deterministic-cassette-replay-and-live-repair.md) — Decision 2 & live repair diff
- [reports/reference/flash-attention-valid.json](reports/reference/flash-attention-valid.json) & [reports/reference/flash-attention-naive-rejected.json](reports/reference/flash-attention-naive-rejected.json)
- [docs/WRITEUP.md](docs/WRITEUP.md), [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md), [LIMITATIONS.md](LIMITATIONS.md), [THIRD_PARTY.md](THIRD_PARTY.md)
