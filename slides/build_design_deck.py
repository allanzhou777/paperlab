"""Build the standalone PaperLab design presentation with ReportLab."""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

COMMIT = "49ece2433dfa853f387e4e49ec9b008cdc5896aa"
REPO = "https://github.com/allanzhou777/paperlab"
WIDTH, HEIGHT = 960, 540
MARGIN = 60
INK = "#132332"
MUTED = "#425668"
ACCENT = "#006855"
PAPER = "#F8FAF8"
DARK = "#122A37"
LIGHT = "#DDEBEA"


def build(destination: Path) -> None:
    pdf = Canvas(str(destination), pagesize=(WIDTH, HEIGHT), invariant=1)
    pdf.setTitle("PaperLab | Design and evidence")
    pdf.setAuthor("Allan Zhou")

    def box(x, y, width, height, color):
        pdf.setFillColor(HexColor(color))
        pdf.rect(x, HEIGHT - y - height, width, height, stroke=0, fill=1)

    def para(value, x, y, width, size=21, color=INK, bold=False):
        style = ParagraphStyle(
            "slide",
            fontName="Helvetica-Bold" if bold else "Helvetica",
            fontSize=size,
            leading=size * 1.24,
            textColor=HexColor(color),
        )
        paragraph = Paragraph(value, style)
        _, height = paragraph.wrap(width, HEIGHT)
        if y + height > HEIGHT - 24:
            raise ValueError(f"Text runs off the slide: {value}")
        paragraph.drawOn(pdf, x, HEIGHT - y - height)
        return height

    def source(label, path):
        url = path if path.startswith("https://") else f"{REPO}/blob/{COMMIT}/{path}"
        return f'<link href="{url}" color="{ACCENT}">{label}</link>'

    def start(title, subtitle=None):
        box(0, 0, WIDTH, HEIGHT, PAPER)
        box(MARGIN, 45, 34, 4, ACCENT)
        para(title, MARGIN, 64, 840, 34, bold=True)
        if subtitle:
            para(subtitle, MARGIN, 116, 840, 19, MUTED)

    def finish(number, *sources):
        box(MARGIN, 482, 840, 1, "#B9CDC9")
        para(" &nbsp;&nbsp; / &nbsp;&nbsp; ".join(sources), MARGIN, 497, 800, 12)
        pdf.setFont("Helvetica", 12)
        pdf.setFillColor(HexColor(MUTED))
        pdf.drawRightString(900, 33, str(number))
        pdf.showPage()

    def section(label, body, x, y, width):
        height = para(label, x, y, width, 22, ACCENT, bold=True)
        para(body, x, y + height + 8, width)

    box(0, 0, WIDTH, HEIGHT, DARK)
    box(MARGIN, 88, 52, 5, "#68D5B7")
    para("PaperLab", MARGIN, 115, 810, 76, "#FFFFFF", bold=True)
    para(
        "Studying AI papers through questions<br/>and executable checks",
        MARGIN,
        220,
        810,
        32,
        LIGHT,
    )
    para("Allan Zhou &nbsp; / &nbsp; az9896 &nbsp; / &nbsp; CS 378", MARGIN, 383, 810, 18, LIGHT)
    para(
        f'<link href="{REPO}" color="#A4E8D4">github.com/allanzhou777/paperlab</link>',
        MARGIN,
        425,
        810,
        16,
        LIGHT,
    )
    para(f"Code snapshot {COMMIT}", MARGIN, 454, 810, 13, LIGHT)
    pdf.showPage()

    start(
        "A study session turns reading into a prediction",
        "PaperLab is a local study tool for readers who want to explain a mechanism and check it.",
    )
    for index, (label, body) in enumerate(
        [
            ("Read the equation", "The Transformer bank puts cited formulas beside the question."),
            (
                "Commit an answer",
                "The tutor saves attempts and confidence. A wrong objective answer can trigger a retry.",
            ),
            (
                "Check a prediction",
                "A registered local experiment runs after the learner submits a prediction and selects Run.",
            ),
        ]
    ):
        y = 179 + index * 91
        box(MARGIN, y + 4, 3, 62, ACCENT)
        para(label, MARGIN + 19, y, 234, 22, bold=True)
        para(body, 320, y, 573, 20)
    finish(
        2,
        source("Transformer question bank", "papers/transformer-attention/study/questions.json"),
        source("Prediction state", "src/paperlab/tutor.py#L260"),
    )

    start("What I built and what I reused")
    section(
        "PaperLab implementation",
        "I scoped the paper mechanisms and reviewed questions, fixtures, and claims. Codex assisted with implementation and tests for the Python tutor, web UI, persistence, and experiment checks.",
        MARGIN,
        151,
        407,
    )
    section(
        "Reused sources",
        "Jane Street’s Socratic Tutor skill informed the diagnostic, retry and evidence map. PaperLab runs its own Python 3.11+ standard-library implementation. The original papers supply the equations.",
        513,
        151,
        387,
    )
    box(MARGIN, 365, 840, 92, "#E4F1EC")
    para("Starting point", 77, 379, 184, 19, bold=True)
    para(
        "At bd0490d the acceptance test had no installed PaperLab CLI. It now invokes both Transformer fixtures and checks the outputs against frozen expected values.",
        259,
        376,
        621,
        19,
    )
    finish(
        3,
        source("Starting commit", f"{REPO}/tree/bd0490d"),
        source("Same acceptance test", "tests/acceptance/test_transformer_attention_cli.py"),
        source("Pinned reuse and license", "THIRD_PARTY.md"),
    )

    start(
        "Decision 1   Make feedback deterministic",
        "Choose rules that the instructor can reproduce offline and inspect in tests.",
    )
    section(
        "Alternative",
        "Use a language model to grade explanations and generate follow-ups. That would require evaluating the grading itself.",
        MARGIN,
        177,
        385,
    )
    section(
        "Implemented",
        "Check choice and numeric answers directly. After a first miss, retain the response and offer a narrower prompt. Learners compare prose with a reviewed answer and assess it themselves.",
        490,
        177,
        408,
    )
    box(MARGIN, 374, 840, 77, "#E4F1EC")
    para(
        "I asked Codex to implement the state transitions. The tests verify that the first miss shows a probe and keeps the reviewed answer hidden.",
        78,
        387,
        803,
        20,
    )
    finish(
        4,
        source("Decision record", "docs/decisions/03-deterministic-socratic-tutor.md"),
        source("Tutor tests", "tests/unit/test_tutor.py"),
        source("Web tests", "tests/unit/test_web.py"),
    )

    start(
        "Decision 2   Choose a fixture that exposes a bug",
        "The debugging problem was a test input that could let a wrong implementation pass.",
    )
    for index, (label, body) in enumerate(
        [
            (
                "Symptom",
                "For the proposed identity-like scores, row and column softmax gave identical matrices.",
            ),
            (
                "Diagnosis",
                "The scores were symmetric. Each row and matching column used the same values and denominator.",
            ),
            (
                "Fix and check",
                "With agent assistance, I selected asymmetric inputs and froze independently derived targets. The wrong-axis variant then failed seven comparisons.",
            ),
        ]
    ):
        y = 177 + index * 82
        para(label, MARGIN, y, 208, 21, ACCENT, bold=True)
        para(body, 271, y, 625, 20)
    para(
        "The first mismatch was unmasked_output_0_0. Expected 1.339523, observed 1.000000.",
        MARGIN,
        437,
        835,
        17,
        MUTED,
    )
    finish(
        5,
        source("Debugging record", "docs/decisions/01-asymmetric-attention-oracle.md"),
        source("Symmetry regression test", "tests/unit/test_oracle_discrimination.py"),
        source("Mutation acceptance test", "tests/acceptance/test_attention_mutants.py"),
    )

    start(
        "The oracle catches a missing causal mask",
        "The evaluator compares measurements from a fresh run against values derived by hand.",
    )
    para("Future-position weight on the public fixture", MARGIN, 180, 830, 23, bold=True)
    for y, values in [
        (237, ("Implementation", "Expected", "Observed", "Verdict")),
        (282, ("Scaled attention with causal mask", "0", "0", "PASS")),
        (327, ("Same fixture with the mask removed", "0", "0.330238", "FAIL")),
    ]:
        box(MARGIN, y - 6, 840, 42, "#E4F1EC" if y == 237 else "#EEF2F1")
        for x, width, value in zip((76, 479, 622, 765), (388, 127, 127, 117), values, strict=True):
            para(value, x, y, width, 18, bold=y == 237 or x == 765)
    para(
        "An illegal position receives zero probability when its logit is masked before softmax.",
        MARGIN,
        404,
        837,
        20,
    )
    finish(
        6,
        source("Hand derivation", "papers/transformer-attention/lab/oracle/derivation.md"),
        source("Valid receipt", "reports/reference/valid.json"),
        source("Missing-mask receipt", "reports/reference/missing-mask.json"),
    )

    start(
        "What the checks establish",
        "PaperLab measures specified behaviors on small inputs and records the learner’s attempts.",
    )
    section(
        "Model behavior",
        "The attention checks establish agreement on two fixed fixtures. The storage lab measures the payload of one dense FP32 score buffer. Full translation quality and end-to-end memory require separate evaluation.",
        MARGIN,
        168,
        408,
    )
    section(
        "Learning behavior",
        "Session history shows attempts and confidence. Free-form explanations rely on self-assessment. A next evaluation would quiz learners on new examples after a delay and score the answers independently.",
        510,
        168,
        390,
    )
    box(MARGIN, 381, 840, 74, "#E4F1EC")
    para(
        "At the cited commit, the offline defense check passed 66 tests and returned the expected valid PASS and missing-mask FAIL.",
        78,
        394,
        799,
        20,
    )
    finish(
        7,
        source("Offline verification command", "scripts/demo-check"),
        source(
            "Storage experiment source", "papers/transformer-attention/lab/attention_storage.py"
        ),
        source("Project limitations", "LIMITATIONS.md"),
    )
    pdf.save()


if __name__ == "__main__":
    build(Path(__file__).with_name("paperlab-design-and-evidence.pdf"))
