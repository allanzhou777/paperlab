# Project limitations

## Scientific scope

- PaperLab verifies four isolated mechanisms on two small fixed inputs per pack. It does not reproduce full training, benchmark results, generalization, throughput, or historical importance for any paper.
- Finite fixtures and selected mutations can expose defects but cannot prove correctness for all matrices or implementations.
- The `1e-9` tolerance has zero observed error across local macOS CPython 3.11-3.14 runs. Linux measurement remains pending, so the contract labels the tolerance provisional.

## Learning scope

- The reviewed workflow applies retrieval, prediction, worked calculation, feedback, reflection, and revisit scheduling. The project has not measured whether this workflow improves learning.
- Numeric and multiple-choice responses can be checked against frozen answers. Free-form explanations and teach-back remain structured self-assessments; PaperLab does not certify mastery.
- Socratic retry probes are question-type templates, not semantically generated follow-ups. The 0–5 display records evidence under explicit rules; it is not an inferred learner model.
- The 1/3/7-day review intervals are transparent defaults, not a validated adaptive-learning algorithm.
- Four architectural/mechanism packs are complete, but the abstraction has not been tested on a theoretical, systems, dataset, or scale-law paper.

## Trust and reproducibility

- PaperLab runs only committed pack-local Python and rejects unknown executors, but it is not a sandbox. Do not use it for untrusted repositories or generated code.
- Initial `uv sync --frozen` may need network access. The graded test and demo path is offline only after setup.
- Sessions and run artifacts are local ignored state. Version 1 has no migration mechanism if their schema changes.

## Catalog provenance

- The private list Sutskever sent Carmack has not been publicly enumerated in a reliable source available to this project. The Carmack interview says “like 40” papers; the versioned Aman snapshot contains 26 visible resources. PaperLab treats these as curriculum provenance, not an authenticated official list.

## Deferred product features

- No PDF ingestion, arbitrary repository cloning, remote hosting, authentication, GPU scheduling, automatic threshold selection, or free-form LLM grading. The web interface is localhost-only and intentionally single-user.
- Optional LLM follow-ups and pack-authoring assistance may be considered only after the deterministic reviewed workflow proves useful in actual study.
