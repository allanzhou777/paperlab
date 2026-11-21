# Build PaperLab Around Verifiable Learning Loops

PaperLab should become a durable bridge between **broad orientation** and **deep, executable understanding**. Allan can continue using Google, fast AI tools, videos, and summaries to get an initial map of a paper; PaperLab begins where passive familiarity stops. For each reviewed paper pack, it will force cold retrieval, map claims to evidence, walk through derivations and code, record a prediction, require human approval of a bounded demonstration, run trusted local code, challenge the result with an independent oracle or control, and preserve both the evidence and the learner's remaining uncertainty. The long-term project can cover the public foundational-paper collections associated with the Carmack/Sutskever story, but the course project will prove the design on one complete pack: *Attention Is All You Need*. The software will not claim that a toy run reproduces a paper's headline result, that an LLM can certify understanding, or that the public collections are Sutskever's authenticated private list. The implementation order is contract-first: freeze one claim, oracle, challenge case, and mutation suite before building the runner or tutor.

## A versioned catalog replaces the mythical official list

The catalog needs explicit provenance because the popular story is not a published syllabus. In the primary public account, John Carmack said Sutskever sent him “like 40 research papers”; that interview does not enumerate them. The [Aman AI Top 30 page](https://aman.ai/primers/ai/top-30-papers/) states a 30-paper framing but exposed **26 named papers or resources on 2026-11-20**, while [30papers.com](https://30papers.com/) describes its own collection as rumored. The primary Carmack account also describes reimplementing fundamentals as a way to understand them, which supports PaperLab's learning method without authenticating either public list ([Dallas Innovates interview](https://dallasinnovates.com/exclusive-qa-john-carmacks-different-path-to-artificial-general-intelligence/)).

PaperLab must therefore call this a **versioned foundational-paper catalog**, not “Ilya's official list.” The first catalog manifest will be `catalogs/aman-top-30-2026-11-20.toml`. It will record the source URL, snapshot date, visible-entry count, stable resource IDs, resource type, canonical URL, and whether a reviewed local pack exists. Catalog order and curriculum order remain separate: a source snapshot should not change when Allan chooses a different learning path. If a better-sourced list appears later, add a new catalog rather than rewriting history.

The initial 26-resource snapshot and recommended dependency tracks are:

| Phase | Track | Resources in the 2026-11-20 Aman snapshot |
|---|---|---|
| 0 | Working vocabulary | Stanford CS231n |
| 1 | Vision and trainability | AlexNet; ResNet; Identity Mappings in Deep Residual Networks; Multi-Scale Context Aggregation by Dilated Convolutions |
| 2 | Recurrence and early attention | The Unreasonable Effectiveness of Recurrent Neural Networks; Understanding LSTM Networks; Recurrent Neural Network Regularization; Neural Machine Translation by Jointly Learning to Align and Translate |
| 3 | Attention and variable structures | Attention Is All You Need; Pointer Networks; Order Matters: Sequence to Sequence for Sets |
| 4 | Memory, relations, and graphs | Neural Turing Machines; A Simple Neural Network Module for Relational Reasoning; Relational Recurrent Neural Networks; Neural Message Passing for Quantum Chemistry |
| 5 | Representation, speech, and scale | Variational Lossy Autoencoder; Deep Speech 2; GPipe; Scaling Laws for Neural Language Models |
| 6 | Description length, complexity, and intelligence | Keeping Neural Networks Simple by Minimizing the Description Length of the Weights; A Tutorial Introduction to the Minimum Description Length Principle; Kolmogorov Complexity and Algorithmic Randomness; The First Law of Complexodynamics; The Coffee Automaton; Machine Super Intelligence |

This sequence is a **prerequisite graph**, not a mandatory reading order. CS231n supplies neural-network and convolution vocabulary; ResNet precedes its identity-mapping analysis; recurrent encoder-decoder models and [Bahdanau attention](https://arxiv.org/abs/1409.0473) explain the bottleneck that Transformers later remove; attention precedes Pointer Networks; and the systems, scaling, and algorithmic-complexity materials come after the learner can distinguish mechanisms from empirical scale. PaperLab should eventually warn about missing prerequisites while still allowing Allan to choose any paper.

The course build starts with Transformer attention even though the ideal historical curriculum reaches it after recurrence and Bahdanau attention. This is intentional: the Transformer's core attention equation and causal mask admit a strong hand-derived oracle, whereas its headline translation results required multi-GPU training and are unsuitable for a laptop reproduction ([Vaswani et al.](https://arxiv.org/abs/1706.03762)). The first software slice is selected for falsifiability; the long-term reading order is selected for understanding.

Every catalog record will eventually carry these fields: stable ID and slug; resource type; title, authors, year, venue, DOI/arXiv ID and pinned version; canonical URL; catalog sources; prerequisite IDs and concepts; topic tags; license and redistribution notes; official-code URL and pinned revision when available; local pack status; evidence kind; estimated compute class; and explicit unsupported headline claims. Paper PDFs should be linked or locally gitignored unless redistribution is clearly permitted.

## One repeatable loop turns reading into durable understanding

The project claim is deliberately narrower than “reproduce foundational AI.”

> Given a reviewed paper pack and a clean local checkout, PaperLab guides a learner through a cited active-learning session, records a prediction, executes one human-approved bounded demonstration of a paper mechanism, checks it through an independently authored oracle or control, and emits an auditable learning-and-evidence receipt.

PaperLab does **not** prove that a paper is correct or historically foundational; reproduce its large-scale headline result; infer mastery from free-form prose; safely execute untrusted repositories; choose scientific thresholds automatically; or certify content generated by the same model that implemented the experiment. `completed`, `verified`, and `self_assessed` are separate statuses. No single “mastery score” will collapse them.

### The exact learner journey

External search and AI tools remain useful for orientation. Allan first gets a broad picture and may save personal notes or links under ignored local state. Those notes are treated as unreviewed drafts: they cannot become model answers, acceptance thresholds, or evidence without explicit human review against a cited source. PaperLab then runs this sequence:

1. **Scope and prerequisites.** Show the pinned source, one supported learning claim, prerequisites, and non-claims. Ask three to five diagnostic questions and point to prerequisite resources when needed.
2. **Cold retrieval.** Before rereading, record what problem the paper addresses, what came before, and what changed. Preserve this answer unchanged as a baseline.
3. **Claim/evidence map.** Separate proposal, mathematical mechanism, empirical evidence, author interpretation, and later historical importance. Link each supported claim to a section, equation, figure, table, or experiment.
4. **Mechanism decomposition.** Name inputs, state, transformations, outputs, invariants, tensor shapes, computational cost, and failure modes.
5. **Worked then faded derivation.** Study one fully solved numerical example, explain why every step exists, then complete missing steps on changed numbers.
6. **Code trace.** Map equations to small functions and predict shapes and values at named checkpoints before writing code.
7. **Prediction before execution.** Commit an expected output, failure, or directional relationship before the run. This prevents post-hoc reinterpretation.
8. **Contract review.** Display the exact claim, command, fixture, expected values, tolerances, compute budget, trust boundary, and non-claims. Execution requires explicit human approval.
9. **Bounded implementation and run.** Execute only the reviewed pack-local mechanism in a fresh directory with fixed inputs, timeout, and result schema.
10. **Independent challenge.** Compare against literal hand values, a held-back fixture, a reference algorithm, an invariant, or a frozen control; then run a plausible mutation or fault.
11. **Evidence limits.** State exactly what the observation establishes and what it leaves unknown.
12. **Teach-back and retrospective.** Explain the mechanism without notes, name the hardest misconception, connect it to one ancestor or descendant, and preserve one open question.
13. **Spaced revisit.** Queue high-value questions based on stored attempts and configurable intervals. Scheduling is a prompt to retrieve, not a claim that the software has found an optimal learning interval.

Retrieval practice, overt responding, worked examples, self-explanation, faded steps, and spacing each have relevant empirical support, but those results do not validate this complete workflow as a mastery measurement. Repeated retrieval improved delayed retention relative to repeated study in controlled experiments ([Karpicke and Roediger](https://doi.org/10.1126/science.1152408)); worked examples and fading can help learners transition from study to problem solving ([Sweller and Cooper](https://www.tandfonline.com/doi/abs/10.1207/s1532690xci0201_3), [Renkl et al.](https://doi.org/10.1023/B:TRUC.0000021815.74806.F6)); and effective self-explanation links solution steps to principles ([Chi et al.](https://onlinelibrary.wiley.com/doi/10.1207/s15516709cog1302_1)). PaperLab uses these as design inputs, not as proof that completing a session equals learning.

### Questions have explicit answer and check types

Every prompt renders the same compact structure: `Question`, `Answer type`, `Source`, `Your answer`, and `Confidence before feedback`. Only after an answer or explicit skip does PaperLab reveal `Reviewed answer`, `Why it matters`, `Check mode`, and a follow-up. Original and revised responses are both retained.

| Answer type | Purpose | Verification policy |
|---|---|---|
| `recall_short` | Reconstruct motivation, definition, or limitation | Structured self-check against required ideas |
| `claim_evidence` | Match a claim to a section, equation, figure, table, or experiment | Exact/set check when choices are frozen; otherwise self-check |
| `numeric` | Compute a scalar, vector, shape, probability, or complexity term | Literal human-authored oracle with tolerance |
| `prediction` | Commit expected behavior before execution | Linked afterward to the receipt; never edited in place |
| `multiple_choice` | Expose a specific misconception through designed distractors | Exact check plus rationale for every choice |
| `derivation_steps` | Fill faded steps and explain their role | Frozen fragments plus structured self-explanation |
| `code_trace` | Predict shapes, values, or control flow | Exact or ordered-trace check when deterministic |
| `implementation` | Implement a mechanism behind a frozen interface | Independent black-box tests and mutations |
| `teach_back` | Explain mechanism, evidence, and limits in free prose | Never auto-certified; compare with a reviewed checklist |

The supported check modes are `exact`, `set`, `numeric_tolerance`, `ordered_trace`, `oracle_command`, `self_check`, and `ungraded`. A pack is invalid if an automatically checked question lacks a frozen expected value and source. Optional LLM assistance may ask follow-up questions or flag possibly missing ideas, but it must be labeled non-authoritative and cannot create model answers, thresholds, oracle values, or PASS/FAIL receipts.

Different paper types share the learning state machine but use different evidence:

| Paper type | Appropriate bounded demonstration | Explicit limit |
|---|---|---|
| Theoretical | Instantiate a definition or lemma numerically; test finite boundary cases or a counterexample when an assumption is removed | Finite checks are not a proof |
| Systems | Replay a tiny protocol trace, inject one failure, and compare state/resource accounting with a reference model | Local timing is not production-scale performance |
| Empirical or scale-driven | Reconstruct design and baselines; test one frozen directional relationship or analyze committed table data | A tiny trend is not the headline empirical result |
| Architectural | Trace a minimal forward pass and test one isolated block against an equation or invariant | Executability is not full-task superiority |
| Evaluation or dataset | Recompute a metric and build a counterexample or slice where aggregation hides failure | Synthetic data is not the original dataset distribution |

Each pack selects one primary `evidence_kind`: `proof_instance`, `system_trace`, `directional_experiment`, `mechanism_oracle`, or `metric_audit`. The engine should not add a plugin architecture until a real second paper proves the first contract insufficient.

### Durable state preserves how understanding changed

Committed paper packs are reviewed curriculum. Personal learning history is ignored local state under `.paperlab/` so pack updates never overwrite it. Each session stores the paper and pack versions, question IDs, original and revised answers, confidence, answer reveal, self-check, prediction, receipt link, misconception, reflection, and review timestamps. A generated `LEARNED.md` may index these artifacts, but it is not the source of truth.

The most useful later view is a memory-reconstruction report: cold answer then versus now, unresolved misconceptions, last verified receipt, changes since the pack version used, overdue high-value questions, and claims the lab never established. Version 1 uses local JSON/JSONL and Markdown; it needs no database or multi-user service.

## Paper packs separate reviewed policy from executable machinery

`paperlab/` is an independent top-level Python 3.11+ `uv` project. Reusable code lives under `src/paperlab/`; source catalogs are versioned separately; every supported resource receives a self-contained pack under `papers/<slug>/`; and course evidence remains ordinary repository documentation rather than runtime logic.

```text
paperlab/
├── README.md
├── PLAN.md
├── pyproject.toml
├── uv.lock
├── .gitignore
├── catalogs/
│   └── aman-top-30-2026-11-20.toml
├── curricula/
│   └── foundational-default.toml      # prerequisite edges and suggested phases
├── src/paperlab/
│   ├── __init__.py
│   ├── cli.py                         # orchestration and stable exit codes
│   ├── catalog.py                     # source catalog and pack discovery
│   ├── models.py                      # immutable typed records
│   ├── content.py                     # reviewed metadata and questions
│   ├── session.py                     # deterministic learning state machine
│   ├── contract.py                    # validate human-owned run policy
│   ├── provenance.py                  # Git/runtime/hash observations
│   ├── runner.py                      # fresh directory and bounded subprocess
│   ├── collector.py                   # strict contained-result parsing
│   ├── evaluator.py                   # pure declared comparisons
│   └── receipt.py                     # JSON source of truth and Markdown view
├── papers/
│   ├── README.md                      # pack-authoring checklist
│   └── transformer-attention/
│       ├── paper.toml
│       ├── SOURCES.md
│       ├── LIMITATIONS.md
│       ├── study/
│       │   ├── guide.md
│       │   ├── questions.json
│       │   └── demo-transcript.json
│       └── lab/
│           ├── repro.toml
│           ├── experiment.py
│           ├── fixtures/{public.json,challenge.json}
│           ├── oracle/{derivation.md,expected.json}
│           └── mutants/{missing_scale.py,wrong_softmax_axis.py,missing_causal_mask.py}
├── tests/
│   ├── unit/
│   ├── acceptance/
│   └── fixtures/
├── docs/
│   ├── CLAIMS.md
│   ├── PACK_AUTHORING.md
│   └── decisions/{01-attention-contract.md,02-fresh-result-boundary.md}
├── reports/reference/
├── scripts/demo-check
└── LIMITATIONS.md
```

Runtime state is ignored:

```text
.paperlab/
├── sessions/<paper>/<session-id>.jsonl
├── predictions/<paper>.jsonl
├── notes/<paper>/{drafts.md,misconceptions.md,reflection.md}
├── review/<paper>.json
└── runs/<run-id>/{stdout.log,stderr.log,metrics.json,receipt.json,receipt.md}
```

AI-generated orientation notes remain in personal `drafts.md` with their links and review state. Only human-reviewed material enters `study/questions.json`, `guide.md`, `repro.toml`, or an oracle.

### Five commands cover the useful core

```bash
paperlab list
paperlab study transformer-attention [--resume SESSION_ID] [--review-due] [--export PATH]
paperlab run transformer-attention [--fixture public|challenge]
paperlab status [transformer-attention]
paperlab demo transformer-attention [--replay papers/transformer-attention/study/demo-transcript.json]
```

The learning state machine is persisted after every transition:

```text
NOT_STARTED -> ORIENTATION -> ACTIVE_RECALL -> PREDICTION
            -> CONTRACT_REVIEW -> APPROVED -> RUNNING
            -> RESULT_REVIEW -> REFLECTION -> COMPLETE
```

Invalid transitions fail explicitly. `demo --replay` traverses the same states using a synthetic reviewed transcript and never represents it as evidence that a person learned.

Module ownership is one-way. Content loading cannot run code. Session logic cannot certify prose. Contracts validate human policy but cannot choose thresholds or execute. Provenance observes state but cannot decide PASS. The runner produces a run record but cannot evaluate it. The collector validates fresh output. The evaluator is a pure function. The receipt renders one immutable evaluation and cannot recompute its verdict. The CLI only orchestrates and maps stable reason codes to exit statuses.

### Three reviewed inputs and one canonical receipt define the boundary

`paper.toml` pins identity, source version, prerequisites, one supported claim, non-claims, and paths to study and lab artifacts. `questions.json` contains stable IDs, stage, objective, prompt, answer type, expected response shape, reviewed answer, required ideas or distractor rationales, precise source locator, and check mode. `repro.toml` uses only `executor = "python-script"`, a pack-local script, pack-local fixture, timeout, fixed seed, result path, and declared finite-metric comparisons. Version 1 rejects unknown executors and arbitrary command strings.

The runner invokes a fixed argument vector with `shell=False`:

```text
[sys.executable, <pack-script>,
 "--fixture", <pack-fixture>,
 "--output", <new-run-dir>/metrics.json,
 "--run-id", <run-id>]
```

Every configured input resolves to a regular file within the committed pack after symlink resolution. The output must not exist before launch, must resolve inside the unique run directory, and must contain the current run ID. A timeout or nonzero exit can never PASS, even if the process leaves plausible metrics. Python's subprocess API supports argument vectors, working directories, captured output, return codes, and timeouts without a shell ([Python `subprocess`](https://docs.python.org/3/library/subprocess.html)).

`metrics.json` contains only `schema_version`, `run_id`, and a finite numeric `metrics` object. The collector size-limits the file and rejects duplicate keys, unknown fields, booleans, missing/extra metrics, `NaN`, infinities, and a mismatched run ID. Python's default JSON decoder accepts non-finite constants, so this rejection must be explicit ([Python `json`](https://docs.python.org/3/library/json.html)).

`receipt.json` is canonical; `receipt.md` is rendered from the same immutable record. The receipt stores schema and run IDs, paper and claim IDs, verdict and stable reason codes, Git commit and clean-tree status, hashes of the source pack/question pack/contract/fixture/script/result, exact argv and resolved directories, runtime versions, seed, timestamps and monotonic duration, return code and timeout, log hashes and paths, every target/tolerance/observation/error/decision, supported claim, non-claims, and limitations path. Required failure codes are `CONTRACT_INVALID`, `DIRTY_TREE`, `COMMAND_TIMEOUT`, `COMMAND_FAILED`, `RESULT_MISSING`, `RESULT_ESCAPE`, `RESULT_INVALID_JSON`, `RESULT_SCHEMA_INVALID`, `RUN_ID_MISMATCH`, and `METRIC_MISMATCH`.

The trust boundary is explicit: PaperLab runs only committed, discovered, pack-local Python from this trusted repository in the active locked environment. It is **not a sandbox**. Version 1 will not clone repositories, run remote scripts, accept shell strings or arbitrary executables, add inherited secrets, schedule GPUs, or execute content generated during the session.

## Transformer attention supplies the first falsifiable pack

The first supported claim is:

> From a clean checkout, the committed standard-library implementation agrees with a separately hand-derived scaled dot-product-attention oracle on public and challenge inputs, enforces causal masking, rejects realistic attention mutations, and emits a fresh provenance-rich receipt.

It explicitly excludes WMT/BLEU reproduction, full Transformer training, throughput or parallelism claims, generalization, historical proof of importance, and any assertion that completing the study session proves mastery. The paper defines attention as `softmax(QK^T / sqrt(d_k))V` and masks illegal future positions before softmax ([Vaswani et al., §3.2](https://arxiv.org/html/1706.03762)). Its reported training scale makes the distinction between mechanism verification and headline-result reproduction essential ([Vaswani et al., §§5–6](https://arxiv.org/html/1706.03762)).

The public oracle must be asymmetric. A previously considered symmetric identity fixture could fail to expose column-wise softmax. Use:

```text
Q = [[1, 0], [1, 1]]
K = [[1, 0], [0, 2]]
V = [[2, 0], [0, 4]]
d_k = 2
```

The scaled score rows are `[1/sqrt(2), 0]` and `[1/sqrt(2), sqrt(2)]`. Independently derived row-wise softmax and output literals are:

```text
weights = [[0.6697615493266569, 0.3302384506733431],
           [0.3302384506733431, 0.6697615493266569]]

output  = [[1.3395230986533138, 1.3209538026933725],
           [0.6604769013466862, 2.6790461973066275]]
```

With the causal mask, row 0 assigns zero probability to position 1 and returns `[2.0, 0.0]`; row 1 remains `[0.6604769013466862, 2.6790461973066275]`. Compare every output entry and the masked future probability. `experiment.py` will use only `math`, `json`, and ordinary lists and loops so the learner must implement the equation directly and the graded demo has no numerical runtime dependency.

Before implementation, Allan must independently derive a second asymmetric 3-by-3 challenge fixture and commit only its literal expected values and derivation. Production tests must invoke the installed CLI; they may not import `experiment.py` or the evaluator to compute expected values. The tolerance is not chosen by an agent: begin with a conservative candidate, measure on supported macOS/Linux Python versions, then freeze and document the narrowest justified value.

The domain mutation suite omits `1/sqrt(d_k)`, normalizes over columns, computes an incorrect transpose/product, applies the mask after softmax, and removes the mask. Infrastructure faults provide a stale valid-looking file, dirty Git tree, timeout, nonzero exit after writing good metrics, mismatched run ID, missing/extra metric, duplicate key, `NaN`, path traversal, and symlink escape. Each must fail for the expected reason code. This demonstrates that the check can disagree with both the paper implementation and the evidence machinery.

The initial study pack will contain 12–15 reviewed questions spanning the paper's motivation, recurrence/convolution comparison, Equation 1, the scaling argument, masking, multi-head roles, positional information, complexity/path-length table, training evidence, unsupported extrapolations, numerical derivation, code trace, prediction, and limitations. One question must explicitly ask why this micro-lab does not reproduce the paper's translation result.

## Six evidence gates deliver the tool without overbuilding it

Each gate is one small reviewable change with one external exit condition. The [course guide](../final%20project/948_final_project_guide-slides.pdf) rewards one consequential workflow, an independent challenge, two controlled human-agent decisions, offline reproducibility, and an honest evidence index; breadth and polish do not replace those artifacts.

| Gate | Deliverable | Exit condition |
|---|---|---|
| 0 — Claim and oracle | Package scaffold; catalog snapshot; Transformer metadata, sources, limitations, public and 3×3 challenge fixtures, hand derivations, expected literals, `repro.toml`, and an installed-CLI acceptance test | Another person can audit the arithmetic without production code; the test fails only because the CLI is not implemented |
| 1 — Smallest vertical slice | Pack/contract parsing, standard-library experiment, one absolute-tolerance evaluator, canonical JSON receipt and Markdown rendering | Public and challenge fixtures PASS through the CLI; a deliberately wrong literal FAILS |
| 2 — Freshness and failures | Unique runs, clean-state rule, hashes, strict JSON, containment, run-ID binding, timeout/nonzero behavior, logs, stable reason codes | Every infrastructure fault is rejected, especially stale output and good-looking output from a failed process |
| 3 — Domain mutations | Missing-scale, wrong-axis, wrong-product, mask-after-softmax, and missing-mask variants | Valid code passes; each mutant fails through the frozen oracle for the expected reason |
| 4 — Learning loop | 12–15 reviewed questions, persistence/resume, delayed reveal, objective checks, structured self-review, prediction, approval, reflection, export, and review queue | An interactive session resumes correctly; deterministic replay traverses all states without claiming learning efficacy |
| 5 — Control and defense | Two real decision records, `CLAIMS.md`, reference receipts, final limitations, setup instructions, and `scripts/demo-check` | From a clean pinned checkout after setup, offline tests pass and the demo produces one fresh PASS plus one expected mutant rejection |

### Two genuine agent-control loops preserve human judgment

The first loop freezes `paper.toml`, public/challenge fixtures, hand oracle, tolerance rationale, and black-box tests before an implementation agent receives one bounded request: implement only `papers/transformer-attention/lab/experiment.py` behind the frozen interface. Allan reads the diff and runs the acceptance test. The observed result—not the agent summary—determines whether to accept, correct the formula/axis/mask, simplify the interface, or cut an unsupported training extension. The record belongs in `docs/decisions/01-attention-contract.md`.

The second loop freezes adversarial cases before an agent implements `runner.py`, `collector.py`, `provenance.py`, and receipt wiring. Allan inspects the diff and runs the stale-file, dirty-tree, timeout, failed-process, run-ID, strict-JSON, traversal, and symlink cases. The result determines whether to tighten containment, reject a broader command interface, or cut the runner to trusted single-process packs. The record belongs in `docs/decisions/02-fresh-result-boundary.md`.

No plan can guarantee that an agent introduces a defect. Preserve the first real correction, rejection, redesign, or measured scope cut that occurs; do not manufacture one. Each decision record must contain the prewritten hypothesis/acceptance rule, bounded request, changed files or commit, command, actual observation, human next decision, regression evidence, and remaining limitation. Chat transcripts can corroborate the request but cannot replace repository evidence.

### The course proof is the same workflow Allan will actually use

| Rubric concern | Durable project evidence |
|---|---|
| Behavior and correctness | Known-state `study → predict → approve → run → receipt` path; public and held-back cases |
| Verification and evidence | Hand oracle, black-box challenge, realistic mutants, infrastructure faults, claim-to-evidence index |
| Architecture and changeability | Paper-pack boundary and one-way engine modules; a second paper later tests generality |
| Agentic control and decisions | Two bounded implementation requests with inspected diffs, falsifiable checks, and recorded human decisions |
| Reproducibility and resilience | Locked setup, offline execution, trusted local fixture, fresh run IDs, reference receipts, useful failure reasons |
| Defense, attribution, and limits | Pinned source/version, reuse ledger, exact non-claims, trusted-code boundary, unsupported case |

One-time setup and the graded offline boundary are separate:

```bash
uv sync --frozen
uv run --offline --no-sync pytest -q
./scripts/demo-check
```

`demo-check` must verify a clean pinned state, replay three representative study interactions, show the learner prediction and approved contract, run the valid implementation, trace one observed value to the hand oracle, run the missing-mask mutant expecting rejection, print both fresh receipt paths, and exit zero only when the valid case passes and the invalid child is rejected. The defense then opens one decision record and states the trusted-code boundary plus one unsupported case.

### Fallbacks protect the core claim

If numerical dependencies are fragile, retain the planned standard-library lab. If training is unstable or slow, remove it; the equation and masking oracle already prove the declared mechanism claim. If the full interactive tutor slips, ship three reviewed questions plus prediction, approval, and receipts, while disclosing the reduced learning scope. If float behavior differs across supported systems, widen the tolerance only after recording measurements. If clean setup needs network access, document that honestly and keep execution offline after `uv sync`. If the generic engine blocks the vertical slice, hard-code the first pack behind the same visible schema and record the scope cut rather than sacrifice a working proof.

Version 1 explicitly defers a second paper, rich prerequisite UI, optional LLM follow-ups, authoring assistance, framework comparison labs, visual dashboards, and new comparator/executor types. It excludes automatic PDF scraping, copyrighted paper mirroring, vector databases, free-form grading, automatic scientific thresholds, arbitrary repository execution, shell commands, remote scripts, GPU orchestration, paid APIs, credentials, container-platform work, and a web UI. After real use of the first pack, the highest-value additions are the prerequisite graph, durable review queue, ancestor/descendant comparison, prediction-versus-receipt view, and pack-authoring linter.

### The next implementation task is fully bounded

The next turn should perform **Gate 0 only**:

> In the existing top-level `paperlab/` directory, scaffold a Python 3.11+ `uv` package with no runtime dependencies and pytest as a development dependency. Create the versioned Aman catalog manifest and curriculum graph, then only the Gate 0 Transformer pack artifacts: `paper.toml`, `SOURCES.md`, `LIMITATIONS.md`, the asymmetric 2-by-2 public fixture, a separately hand-derived 3-by-3 challenge fixture, `oracle/derivation.md`, literal `expected.json`, `repro.toml`, and a black-box acceptance test for a not-yet-existing `paperlab run transformer-attention`. Do not implement `src/paperlab` or `experiment.py`. Run the formatter and test command once, confirm the documented CLI-not-found failure, and commit the contract-first baseline as one small reviewable change.

Before that task starts, Allan must approve only three policy choices: the repository name `paperlab`, ignored local storage for personal answers, and the first supported paper. Those choices are fixed by this plan unless he explicitly changes them. Gate 0 arithmetic, source review, and test authoring are implementation work, not unresolved architecture.

## Conclusion

PaperLab is useful precisely because it refuses to flatten research into summaries or “one epoch” demos. It preserves the sequence that creates technical judgment: retrieve, derive, trace, predict, implement, challenge, delimit, and revisit. The course requirement supplies a deadline and an evidence discipline, but the same paper-pack boundary and learning history can support years of study.

The first pack should prove that the loop is worth repeating before the repository accumulates a shallow catalog. Once Transformer attention survives independent oracles, mutations, offline replay, and Allan's own return visit, the second paper should be chosen to pressure-test the abstraction—probably ResNet identity propagation or message-passing permutation invariance—not merely to increase the paper count.
