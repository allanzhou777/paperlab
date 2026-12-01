# Final project submission

- **Project:** PaperLab
- **Student:** Allan Zhou
- **UT EID:** az9896
- **Team:** Solo
- **Repository:** <https://github.com/allanzhou777/paperlab>
- **Code commit described by the slides:** `5e70c5e`
- **Slide PDF:** `slides/paperlab-final.pdf`
- **Editable slides with speaker notes:** `slides/paperlab-final.pptx`

## Known-state check

Requirements: Python 3.11 or newer and uv 0.12 or newer.

```bash
uv sync --frozen
./scripts/demo-check
```

Expected result: 60 tests pass, the valid Transformer mechanism reports `PASS`, and
the missing-causal-mask implementation reports the expected `FAIL` with
`METRIC_MISMATCH`.

## Live interface

```bash
uv run paperlab serve
```

Open <http://127.0.0.1:8000>. Use **Start Socratic quiz** for the learner-driven
workflow or **Run reviewed replay** for the deterministic presentation fallback.

## Evidence index

- `docs/CLAIMS.md` maps claims to commands and committed evidence.
- `docs/decisions/01-asymmetric-attention-oracle.md` records Decision 1 and the
  debugging story.
- `docs/decisions/03-deterministic-socratic-tutor.md` records Decision 2.
- `reports/reference/valid.json` and `reports/reference/missing-mask.json` are the
  committed valid and deliberately broken reference results.
- `LIMITATIONS.md` states the unsupported scientific and learning cases.
- `THIRD_PARTY.md` pins reused tools and the Jane Street interaction source.

The project started from the contract-only commit `bd0490d`. At that point, the
black-box acceptance test could not run because the `paperlab` executable did not
exist. Commit `a579f84` added the smallest passing vertical slice. The slides describe
the tested implementation at `5e70c5e`; later commits only package submission files.
