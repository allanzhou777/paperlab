# Decision 3: deterministic Socratic tutor, not an LLM wrapper

## Problem

The reviewed replay is reproducible, but it cannot quiz a learner: it prints both the
question and stored answer. A useful study tool must wait for the learner, preserve the
first attempt, and withhold feedback long enough to force retrieval.

## Source and bounded adaptation

Jane Street's MIT-licensed Socratic Tutor skill proposes a diagnostic, one question at a
time, a narrower follow-up after a wrong answer, and strict 0–5 skill levels. The pinned
source and reuse boundary are in `THIRD_PARTY.md`.

## Alternatives considered

1. Call an LLM to invent follow-ups and grade every response. This is more conversational,
   but makes the core workflow dependent on credentials, network access, nondeterministic
   output, and an unverified semantic judge.
2. Show ordinary flashcards with a reveal button. This is deterministic but does not
   preserve a diagnostic, confidence, retry behavior, or evidence by subskill.
3. Implement a deterministic tutoring state machine over reviewed paper questions.

## Decision

Choose the deterministic state machine. Objective multiple-choice and numeric questions
receive exact checks. The first incorrect objective answer triggers a question-type probe
without revealing the reviewed answer; the second attempt ends the loop. Free-form answers
are never silently graded by string similarity: the learner compares against a reviewed
answer and records incorrect, partial, or correct. Every transition is persisted locally.

The 0–5 display is explicitly an evidence map, not a mastery estimate. A retry or partial
self-assessment counts as failure evidence, and level 5 remains unavailable without clean
independent checks and an edge-case question.

## Evidence

```bash
uv run --offline --no-sync pytest -q tests/unit/test_tutor.py tests/unit/test_web.py
```

The tests check answer withholding, narrower retry, diagnostic stopping, strict evidence
levels, HTML rendering, and completion across every reviewed Transformer question. The
existing replay remains the credential-free fallback for a known-state course demo.

## Remaining limitation

The probes are reviewed templates, not semantic follow-ups, and prose assessment is honest
self-report. PaperLab therefore supports retrieval practice and traceable checks; it does
not claim adaptive instruction or measured mastery.
