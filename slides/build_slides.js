const pptxgen = require("pptxgenjs");

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "Allan Zhou";
pptx.subject = "CS 378 Agentic Software Engineering final project";
pptx.title = "PaperLab final project";
pptx.company = "The University of Texas at Austin";
pptx.lang = "en-US";
pptx.theme = {
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  lang: "en-US",
};
pptx.defineSlideMaster({
  title: "DARK",
  background: { color: "111827" },
  objects: [
    {
      text: {
        text: "PAPERLAB",
        options: {
          x: 0.62,
          y: 0.25,
          w: 2.2,
          h: 0.25,
          fontFace: "Arial",
          fontSize: 9,
          bold: true,
          color: "38BDF8",
          charSpacing: 1.7,
          margin: 0,
          isTextBox: true,
        },
      },
    },
  ],
  slideNumber: {
    x: 12.1,
    y: 7.08,
    w: 0.5,
    h: 0.2,
    fontFace: "Arial",
    fontSize: 9,
    color: "94A3B8",
    align: "right",
    margin: 0,
    isTextBox: true,
  },
});

const C = {
  bg: "111827",
  panel: "1F2937",
  panel2: "0F172A",
  white: "F8FAFC",
  muted: "CBD5E1",
  dim: "94A3B8",
  cyan: "38BDF8",
  green: "4ADE80",
  red: "FB7185",
  yellow: "FACC15",
};

const repo = "https://github.com/allanzhou777/paperlab";
const codeCommit = "5e70c5e";

function addTitle(slide, title, subtitle) {
  slide.addText(title, {
    x: 0.62,
    y: 0.62,
    w: 11.95,
    h: 0.58,
    fontFace: "Arial",
    fontSize: 30,
    bold: true,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  if (subtitle) {
    slide.addText(subtitle, {
      x: 0.62,
      y: 1.25,
      w: 11.95,
      h: 0.35,
      fontFace: "Arial",
      fontSize: 14,
      color: C.muted,
      margin: 0,
      isTextBox: true,
    });
  }
}

function addFooter(slide, evidence, url) {
  slide.addText(evidence, {
    x: 0.62,
    y: 7.02,
    w: 10.9,
    h: 0.22,
    fontFace: "Arial",
    fontSize: 9,
    color: C.dim,
    hyperlink: { url },
    margin: 0,
    isTextBox: true,
  });
}

function addBulletList(slide, items, x, y, w, h, options = {}) {
  const runs = [];
  items.forEach((item, index) => {
    runs.push({
      text: item,
      options: {
        bullet: { indent: 18 },
        hanging: 4,
        breakLine: index < items.length - 1,
        paraSpaceAfterPt: options.paraSpaceAfterPt || 12,
      },
    });
  });
  slide.addText(runs, {
    x,
    y,
    w,
    h,
    fontFace: "Arial",
    fontSize: options.fontSize || 18,
    color: options.color || C.white,
    breakLine: false,
    valign: "top",
    margin: 0,
    isTextBox: true,
  });
}

function addStat(slide, number, label, x, y, color = C.cyan) {
  slide.addText(number, {
    x,
    y,
    w: 2.25,
    h: 0.62,
    fontFace: "Arial",
    fontSize: 38,
    bold: true,
    color,
    margin: 0,
    isTextBox: true,
  });
  slide.addText(label, {
    x,
    y: y + 0.68,
    w: 2.25,
    h: 0.5,
    fontFace: "Arial",
    fontSize: 13,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
}

function addPanel(slide, x, y, w, h, color = C.panel) {
  slide.addShape(pptx.ShapeType.roundRect, {
    x,
    y,
    w,
    h,
    rectRadius: 0.08,
    fill: { color },
    line: { color, transparency: 100 },
  });
}

// Slide 1: What you built
{
  const slide = pptx.addSlide("DARK");
  slide.addText("PaperLab", {
    x: 0.72,
    y: 1.28,
    w: 6.2,
    h: 0.9,
    fontFace: "Arial",
    fontSize: 48,
    bold: true,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Study foundational AI papers with questions that lead to executable evidence", {
    x: 0.72,
    y: 2.28,
    w: 7.9,
    h: 1.15,
    fontFace: "Arial",
    fontSize: 24,
    color: C.muted,
    margin: 0,
    breakLine: false,
    isTextBox: true,
  });
  slide.addText("Demo", {
    x: 0.72,
    y: 4.18,
    w: 1.2,
    h: 0.32,
    fontFace: "Arial",
    fontSize: 14,
    bold: true,
    color: C.cyan,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Answer a Transformer question, predict a masking failure, then run the valid and broken mechanisms.", {
    x: 0.72,
    y: 4.52,
    w: 7.6,
    h: 0.85,
    fontFace: "Arial",
    fontSize: 19,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  addPanel(slide, 9.2, 1.28, 3.3, 4.55, C.panel2);
  addStat(slide, "4", "paper packs", 9.68, 1.85);
  addStat(slide, "60", "passing tests", 9.68, 3.35, C.green);
  addStat(slide, "0", "runtime dependencies", 9.68, 4.85, C.yellow);
  slide.addText("Allan Zhou · az9896 · Solo project", {
    x: 0.72,
    y: 6.18,
    w: 5.3,
    h: 0.3,
    fontFace: "Arial",
    fontSize: 14,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  slide.addText(repo, {
    x: 0.72,
    y: 6.52,
    w: 5.9,
    h: 0.28,
    fontFace: "Arial",
    fontSize: 12,
    color: C.cyan,
    hyperlink: { url: repo },
    margin: 0,
    isTextBox: true,
  });
  slide.addText(`Code commit ${codeCommit}`, {
    x: 9.22,
    y: 6.53,
    w: 3.25,
    h: 0.26,
    fontFace: "Courier New",
    fontSize: 12,
    color: C.dim,
    align: "right",
    margin: 0,
    isTextBox: true,
  });
  slide.addNotes(`
PaperLab is for a student who wants to understand why a foundational result matters, not only read a summary.

The demo starts with the Transformer pack. I answer one diagnostic question. PaperLab records confidence and withholds the reviewed answer. I then lock a prediction about what will break without causal masking. Finally, the runner executes a valid implementation and a missing-mask implementation against independently derived values.

The claim is intentionally narrow. I am demonstrating a learning and evidence workflow, not reproducing Transformer training or BLEU scores.

Repository: ${repo}
Code described by these slides: ${codeCommit}
`);
}

// Slide 2: Contributions
{
  const slide = pptx.addSlide("DARK");
  addTitle(slide, "What I contributed", "A deterministic learning application and evidence runner built from a contract-only starting point");
  addPanel(slide, 0.62, 1.85, 3.45, 4.55);
  addPanel(slide, 4.32, 1.85, 4.65, 4.55, C.panel2);
  addPanel(slide, 9.22, 1.85, 3.45, 4.55);

  slide.addText("STARTING POINT", {
    x: 0.92,
    y: 2.18,
    w: 2.85,
    h: 0.28,
    fontFace: "Arial",
    fontSize: 13,
    bold: true,
    color: C.red,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("bd0490d", {
    x: 0.92,
    y: 2.58,
    w: 2.85,
    h: 0.48,
    fontFace: "Courier New",
    fontSize: 27,
    bold: true,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  addBulletList(slide, [
    "Paper identity and claim",
    "Hand-derived fixtures",
    "A black-box test that failed because no CLI existed",
  ], 0.92, 3.28, 2.75, 2.45, { fontSize: 16 });

  slide.addText("PROJECT CODE", {
    x: 4.68,
    y: 2.18,
    w: 3.9,
    h: 0.28,
    fontFace: "Arial",
    fontSize: 13,
    bold: true,
    color: C.cyan,
    margin: 0,
    isTextBox: true,
  });
  addBulletList(slide, [
    "Tutor and study state machines",
    "Contract loader, subprocess runner, strict collector, evaluator and receipts",
    "Four paper mechanisms, eight broken variants and 60 tests",
    "Plain localhost interface and deterministic replay",
  ], 4.68, 2.62, 3.95, 3.15, { fontSize: 17, paraSpaceAfterPt: 15 });

  slide.addText("REUSED", {
    x: 9.53,
    y: 2.18,
    w: 2.8,
    h: 0.28,
    fontFace: "Arial",
    fontSize: 13,
    bold: true,
    color: C.yellow,
    margin: 0,
    isTextBox: true,
  });
  addBulletList(slide, [
    "Python 3.11+ standard library",
    "uv, pytest, Ruff and Hatchling as development tools",
    "Four interaction ideas from Jane Street's MIT-licensed tutor skill",
  ], 9.53, 2.62, 2.78, 2.7, { fontSize: 16 });
  slide.addText("Agent assistance", {
    x: 9.53,
    y: 5.45,
    w: 2.4,
    h: 0.26,
    fontFace: "Arial",
    fontSize: 13,
    bold: true,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Planning, implementation and test drafting. I retained the scoped claims, acceptance checks and final decisions.", {
    x: 9.53,
    y: 5.76,
    w: 2.78,
    h: 0.52,
    fontFace: "Arial",
    fontSize: 12,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
  addFooter(
    slide,
    "Evidence: BUILD_STEPS.md · THIRD_PARTY.md · commits bd0490d through 5e70c5e",
    `${repo}/blob/${codeCommit}/BUILD_STEPS.md`,
  );
  slide.addNotes(`
I started from scratch. Commit bd0490d froze the contract and independent values before production code existed. Its black-box acceptance test intentionally failed because the paperlab executable did not exist. Gate 1 added the smallest implementation that could make the public and challenge checks pass.

The center column is the software I added. The runtime uses only Python standard-library modules. This matters because the professor can run the core workflow without credentials, a hosted model or a paid service.

The Jane Street skill contributed interaction ideas, not runtime code. THIRD_PARTY.md pins its exact revision. I implemented the Python state machine, persistence, grading boundary and web flow.

Agent assistance covered planning, code generation and tests. I reviewed the claims, chose the bounded scientific scope, accepted or rejected design changes and take responsibility for the submitted result.
`);
}

// Slide 3: Decision 1 and debugging story
{
  const slide = pptx.addSlide("DARK");
  addTitle(slide, "Decision 1 and debugging story", "The first tiny attention fixture could not detect the wrong softmax axis");

  slide.addText("Symptom", {
    x: 0.72,
    y: 1.92,
    w: 2.1,
    h: 0.36,
    fontFace: "Arial",
    fontSize: 20,
    bold: true,
    color: C.red,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Row-wise and column-wise softmax produced the same matrix for the proposed identity-like scores.", {
    x: 0.72,
    y: 2.4,
    w: 5.1,
    h: 0.9,
    fontFace: "Arial",
    fontSize: 19,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });

  slide.addText("Cause", {
    x: 0.72,
    y: 3.57,
    w: 2.1,
    h: 0.36,
    fontFace: "Arial",
    fontSize: 20,
    bold: true,
    color: C.yellow,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("The symmetric fixture preserved the defect. Normalized weights looked plausible even when the implementation used the wrong dimension.", {
    x: 0.72,
    y: 4.05,
    w: 5.1,
    h: 1.0,
    fontFace: "Arial",
    fontSize: 19,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });

  addPanel(slide, 6.35, 1.85, 6.25, 4.8, C.panel2);
  slide.addText("Replacement fixture", {
    x: 6.76,
    y: 2.18,
    w: 3.1,
    h: 0.34,
    fontFace: "Arial",
    fontSize: 20,
    bold: true,
    color: C.cyan,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Q differs from K, so the score matrix is asymmetric", {
    x: 6.76,
    y: 2.64,
    w: 4.8,
    h: 0.45,
    fontFace: "Arial",
    fontSize: 18,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("wrong-softmax-axis", {
    x: 6.76,
    y: 3.48,
    w: 3.4,
    h: 0.38,
    fontFace: "Courier New",
    fontSize: 18,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("7", {
    x: 10.45,
    y: 3.25,
    w: 1.2,
    h: 0.8,
    fontFace: "Arial",
    fontSize: 44,
    bold: true,
    color: C.red,
    align: "right",
    margin: 0,
    isTextBox: true,
  });
  slide.addText("failed comparisons", {
    x: 9.48,
    y: 4.07,
    w: 2.18,
    h: 0.32,
    fontFace: "Arial",
    fontSize: 13,
    color: C.muted,
    align: "right",
    margin: 0,
    isTextBox: true,
  });
  slide.addText("What changed", {
    x: 6.76,
    y: 4.72,
    w: 2.2,
    h: 0.3,
    fontFace: "Arial",
    fontSize: 16,
    bold: true,
    color: C.green,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("I rejected the symmetric candidate, froze asymmetric 2x2 and 3x3 literals, and kept a regression test for the rejected case.", {
    x: 6.76,
    y: 5.12,
    w: 5.25,
    h: 0.95,
    fontFace: "Arial",
    fontSize: 18,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  addFooter(
    slide,
    "Evidence: docs/decisions/01-asymmetric-attention-oracle.md · tests/unit/test_oracle_discrimination.py",
    `${repo}/blob/${codeCommit}/docs/decisions/01-asymmetric-attention-oracle.md`,
  );
  slide.addNotes(`
This is the real debugging story I preserved instead of manufacturing one later.

I asked the agent to select a tiny attention fixture that could discriminate five realistic mistakes. The first proposal used identity-like Q and K values because they were easy to calculate. The symptom was that wrong-axis softmax still looked correct.

I narrowed the cause mathematically. The score matrix was symmetric, so the row and corresponding column had the same logits and denominator. The fixture could never catch the mutation.

I rejected it before building the evaluator and replaced it with Q not equal to K. The resulting score matrix is asymmetric. The committed wrong-softmax-axis implementation now fails seven comparisons. The unit test retains the symmetric counterexample so the same mistake cannot return.
`);
}

// Slide 4: Decision 2
{
  const slide = pptx.addSlide("DARK");
  addTitle(slide, "Tutor design decision", "Use a deterministic Socratic state machine instead of an LLM grader");
  addPanel(slide, 0.68, 1.84, 5.72, 4.95);
  addPanel(slide, 6.72, 1.84, 5.92, 4.95, C.panel2);

  slide.addText("Alternative considered", {
    x: 1.05,
    y: 2.18,
    w: 3.3,
    h: 0.34,
    fontFace: "Arial",
    fontSize: 20,
    bold: true,
    color: C.red,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Ask a hosted model to invent follow-ups and grade every answer", {
    x: 1.05,
    y: 2.72,
    w: 4.9,
    h: 0.82,
    fontFace: "Arial",
    fontSize: 22,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  addBulletList(slide, [
    "Requires credentials and network access",
    "Produces nondeterministic feedback",
    "Would make an unverified semantic judge part of the core claim",
  ], 1.05, 3.92, 4.75, 2.05, { fontSize: 17 });

  slide.addText("Implemented", {
    x: 7.1,
    y: 2.18,
    w: 2.5,
    h: 0.34,
    fontFace: "Arial",
    fontSize: 20,
    bold: true,
    color: C.green,
    margin: 0,
    isTextBox: true,
  });
  addBulletList(slide, [
    "Three-question diagnostic across subskills",
    "One question at a time with confidence recorded",
    "First wrong objective answer gets a narrower retry without the answer",
    "Exact checks for numeric and multiple-choice answers",
    "Reviewed comparison plus honest self-assessment for prose",
  ], 7.1, 2.72, 4.9, 3.25, { fontSize: 17, paraSpaceAfterPt: 14 });
  slide.addText("Evidence, not mastery", {
    x: 7.1,
    y: 5.98,
    w: 3.4,
    h: 0.32,
    fontFace: "Arial",
    fontSize: 16,
    bold: true,
    color: C.cyan,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("The 0–5 map records completed checks. PaperLab does not claim to understand prose or measure learning.", {
    x: 7.1,
    y: 6.32,
    w: 4.95,
    h: 0.33,
    fontFace: "Arial",
    fontSize: 11,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
  addFooter(
    slide,
    "Evidence: src/paperlab/tutor.py · tests/unit/test_tutor.py · THIRD_PARTY.md",
    `${repo}/blob/${codeCommit}/src/paperlab/tutor.py`,
  );
  slide.addNotes(`
The user-facing goal changed during development. The project began as an executable paper reproduction runner, but I wanted something I would actually use for exam-style study.

I considered calling an LLM for follow-ups and grading. That would make the interface more conversational, but it would weaken the software claim. The core workflow would depend on credentials, network access and a nondeterministic judge.

I instead adapted four interaction ideas from Jane Street's MIT-licensed Socratic Tutor skill and implemented them as a deterministic state machine. The first wrong objective answer gets a narrower question without revealing the reviewed answer. Free-form prose is never silently graded by string similarity.

The tests drive a full session across every reviewed Transformer question and verify that the answer remains hidden during the retry.
`);
}

// Slide 5: Evaluation evidence
{
  const slide = pptx.addSlide("DARK");
  addTitle(slide, "Evaluation evidence", "The same public path accepts the valid mechanism and rejects a plausible wrong one");

  addPanel(slide, 0.72, 1.85, 5.85, 4.78, C.panel2);
  addPanel(slide, 6.78, 1.85, 5.85, 4.78, C.panel2);
  slide.addText("VALID ATTENTION", {
    x: 1.08,
    y: 2.2,
    w: 2.6,
    h: 0.3,
    fontFace: "Arial",
    fontSize: 14,
    bold: true,
    color: C.green,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("PASS", {
    x: 1.08,
    y: 2.67,
    w: 2.6,
    h: 0.72,
    fontFace: "Arial",
    fontSize: 42,
    bold: true,
    color: C.green,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("causal_output_0_0", {
    x: 1.08,
    y: 3.74,
    w: 3.15,
    h: 0.34,
    fontFace: "Courier New",
    fontSize: 16,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("target 2.0000\nobserved 2.0000", {
    x: 1.08,
    y: 4.17,
    w: 3.4,
    h: 0.82,
    fontFace: "Courier New",
    fontSize: 19,
    color: C.white,
    breakLine: false,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Every declared metric agrees within 1e-9 on the public fixture.", {
    x: 1.08,
    y: 5.55,
    w: 4.8,
    h: 0.6,
    fontFace: "Arial",
    fontSize: 17,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });

  slide.addText("MISSING CAUSAL MASK", {
    x: 7.14,
    y: 2.2,
    w: 3.3,
    h: 0.3,
    fontFace: "Arial",
    fontSize: 14,
    bold: true,
    color: C.red,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("FAIL", {
    x: 7.14,
    y: 2.67,
    w: 2.6,
    h: 0.72,
    fontFace: "Arial",
    fontSize: 42,
    bold: true,
    color: C.red,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("causal_output_0_0", {
    x: 7.14,
    y: 3.74,
    w: 3.15,
    h: 0.34,
    fontFace: "Courier New",
    fontSize: 16,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("target 2.0000\nobserved 1.3395", {
    x: 7.14,
    y: 4.17,
    w: 3.55,
    h: 0.82,
    fontFace: "Courier New",
    fontSize: 19,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("future attention weight becomes 0.3302 instead of 0.0000", {
    x: 7.14,
    y: 5.55,
    w: 4.75,
    h: 0.62,
    fontFace: "Arial",
    fontSize: 17,
    color: C.muted,
    margin: 0,
    isTextBox: true,
  });
  addFooter(
    slide,
    "Evidence: reports/reference/valid.json · reports/reference/missing-mask.json · tests/acceptance/test_attention_mutants.py",
    `${repo}/blob/${codeCommit}/reports/reference/valid.json`,
  );
  slide.addNotes(`
This is the test I would show when the staff asks for a check that catches a wrong result.

Both programs run through the installed paperlab CLI, the same subprocess runner, strict collector and evaluator. The expected numbers are committed literals from a separate hand derivation. The evaluator does not import the experiment to calculate its own target.

The valid implementation produces exactly 2.0 for the first causal output. The missing-mask variant produces about 1.3395 and assigns 0.3302 attention to a future position that should have zero weight. It exits normally and produces plausible numbers, but PaperLab still rejects it with METRIC_MISMATCH.

The full suite also covers seven other broken mechanisms, stale run IDs, failed processes with good-looking output, malformed JSON and path escape attempts.
`);
}

// Slide 6: What remains
{
  const slide = pptx.addSlide("DARK");
  addTitle(slide, "What remains", "The current checks support a bounded claim and leave important cases open");
  slide.addText("Supported now", {
    x: 0.76,
    y: 1.88,
    w: 3.2,
    h: 0.38,
    fontFace: "Arial",
    fontSize: 22,
    bold: true,
    color: C.green,
    margin: 0,
    isTextBox: true,
  });
  addBulletList(slide, [
    "Four architectural mechanisms on small committed fixtures",
    "Objective Q&A checks plus reviewed self-assessment",
    "Offline reproducibility from a clean Git checkout",
  ], 0.76, 2.48, 5.45, 2.25, { fontSize: 19, paraSpaceAfterPt: 18 });

  slide.addText("Unsupported case", {
    x: 6.72,
    y: 1.88,
    w: 3.2,
    h: 0.38,
    fontFace: "Arial",
    fontSize: 22,
    bold: true,
    color: C.red,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("A theory, dataset or scaling-law paper whose main contribution cannot be represented by one small deterministic mechanism", {
    x: 6.72,
    y: 2.48,
    w: 5.55,
    h: 1.25,
    fontFace: "Arial",
    fontSize: 22,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });

  addPanel(slide, 0.76, 5.08, 11.55, 1.22, C.panel2);
  slide.addText("Next evaluation", {
    x: 1.12,
    y: 5.38,
    w: 2.25,
    h: 0.3,
    fontFace: "Arial",
    fontSize: 16,
    bold: true,
    color: C.cyan,
    margin: 0,
    isTextBox: true,
  });
  slide.addText("Use PaperLab for several study sessions, inspect failure patterns, then test whether review scheduling improves delayed recall. Add a non-mechanism pack only after defining an independent evaluation contract.", {
    x: 3.15,
    y: 5.31,
    w: 8.62,
    h: 0.65,
    fontFace: "Arial",
    fontSize: 17,
    color: C.white,
    margin: 0,
    isTextBox: true,
  });
  addFooter(
    slide,
    "Evidence: LIMITATIONS.md · papers/*/LIMITATIONS.md · docs/CLAIMS.md",
    `${repo}/blob/${codeCommit}/LIMITATIONS.md`,
  );
  slide.addNotes(`
I will close with the boundary rather than a feature wish list.

PaperLab verifies four small architectural mechanisms. It does not reproduce full training, benchmark performance, generalization or historical importance. The questions do not prove that a learner mastered a paper. The prose path relies on honest self-assessment.

The specific unsupported case is a paper whose contribution is primarily theoretical, a dataset, or a scale relationship. The current abstraction expects a small executable mechanism with an independent oracle, so it has not established that it can handle those paper types.

My next step would be evaluation before more features. I would use the tool for repeated study sessions, examine misconceptions and delayed review performance, then decide whether the scheduling rules need to change. I would add a non-mechanism pack only after defining what independent evidence could reject a wrong result.
`);
}

async function main() {
  await pptx.writeFile({ fileName: "slides/paperlab-final.pptx" });
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
