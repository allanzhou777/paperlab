# Third-Party Attribution & Reuse Boundary

## Lineage from PaperLab v1 (`v1-study-tool`)

`PaperForge` is a clean-slate architectural replacement of our earlier `v1-study-tool` tag in `github.com/allanzhou777/paperlab`. From `v1-study-tool`, we retained only the conceptual verification discipline (git clean-tree provenance checks, fresh run-ID binding, strict non-finite JSON rejection, and explicit claim/limitation indexing). All runtime code (`src/paperforge/`), the FlashAttention benchmark (`benchmarks/flash-attention/`), multi-agent orchestration, AST anti-cheat guard, isolated RSS sandbox, Hypothesis fuzzing, AST mutator, LLM VCR cassettes, and the Agent Trace & Diff Workbench UI were built new for `PaperForge`.

## Pinned Runtime & Development Dependencies (`pyproject.toml` / `uv.lock`)

- **Python 3.12** standard library (`ast`, `difflib`, `http.server`, `json`, `resource`, `subprocess`, `tomllib`, `uuid`).
- **NumPy (`>=2.0,<3`)** — array computation inside benchmarks, oracles, and log-log scaling regression.
- **Hypothesis (`>=6.100,<7`)** — property-based edge-case generation and input fuzzing (`src/paperforge/verify/properties.py`).
- **Pydantic (`>=2.9,<3`)** — strict schema validation for specs, agent trajectories, verification reports, and receipts (`src/paperforge/models.py`).
- **HTTPX (`>=0.27,<1`)** — synchronous HTTP client for Fireworks, OpenAI, Anthropic, and Ollama APIs, plus UI integration tests.
- **Rich (`>=13.9,<15`)** — terminal formatting in `src/paperforge/cli.py`.
- **pytest (`>=8.3,<9`) & Ruff (`>=0.9,<1`)** — test runner and static linter.

## Live LLM Providers Recorded in Cassette

- **Fireworks AI Serverless Inference** (`https://api.fireworks.ai/inference/v1`):
  - `accounts/fireworks/models/deepseek-v4p1-flash` (`SpecAgent`, `ImplementerAgent`)
  - `accounts/fireworks/models/qwen3p8-2p4t-a95b` (`RedTeamAgent`)

## Scientific Paper Reference

- **FlashAttention:** Dao, T., Fu, D. Y., Ermon, S., Rudra, A., & Ré, C. (2022). *FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness*. NeurIPS 2022.
