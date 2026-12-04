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

    def bullets(items, x, y, width, size=21):
        for item in items:
            pdf.setFillColor(HexColor(ACCENT))
            pdf.circle(x + 4, HEIGHT - y - size * 0.55, 2.7, stroke=0, fill=1)
            y += para(item, x + 19, y, width - 19, size) + 13

    def section(label, items, x, y, width):
        height = para(label, x, y, width, 22, ACCENT, bold=True)
        bullets(items, x, y + height + 15, width)

    box(0, 0, WIDTH, HEIGHT, DARK)
    box(MARGIN, 88, 52, 5, "#68D5B7")
    para("PaperLab", MARGIN, 115, 810, 76, "#FFFFFF", bold=True)
    para(
        "A local tutor for foundational AI papers",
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

    start("What happens in a study session")
    for index, (label, body) in enumerate(
        [
            ("Read", "See the relevant equation and its page citation."),
            ("Answer", "Save an attempt and confidence. A first miss can trigger a hint."),
            ("Test", "Lock a prediction, then run the local experiment and see the result."),
        ]
    ):
        y = 148 + index * 92
        box(MARGIN, y, 36, 36, ACCENT)
        para(str(index + 1), MARGIN + 11, y + 4, 20, 21, "#FFFFFF", bold=True)
        para(label, MARGIN + 57, y + 3, 138, 23, bold=True)
        para(body, 251, y + 5, 635, 21)
    finish(
        2,
        source("Transformer question bank", "papers/transformer-attention/study/questions.json"),
        source("Prediction state", "src/paperlab/tutor.py#L260"),
    )

    start("What I built and what I reused")
    section(
        "PaperLab implementation",
        (
            "I scoped the mechanisms and reviewed the questions and fixtures.",
            "Codex helped build and test the tutor, web UI, and experiment runner.",
            "The tutor saves answers across restarts.",
        ),
        MARGIN,
        151,
        407,
    )
    section(
        "Reused sources",
        (
            "Jane Street inspired the diagnostic, retries, and progress map.",
            "The original papers supply the equations.",
            "The app runs on Python 3.11+.",
        ),
        513,
        151,
        387,
    )
    box(MARGIN, 359, 840, 92, "#E4F1EC")
    para("Starting point", 77, 371, 184, 19, bold=True)
    para(
        "<b>bd0490d</b> &nbsp; Test failed because the CLI was missing.<br/>"
        "<b>49ece24</b> &nbsp; The same test passes on both Transformer fixtures.",
        259,
        371,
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
        "Decision 1. How should the tutor give feedback?",
    )
    section(
        "Alternative",
        (
            "Ask an LLM to grade prose and write follow-ups.",
            "That adds a grading system we would have to validate.",
        ),
        MARGIN,
        148,
        385,
    )
    section(
        "Implemented",
        (
            "Check choice and numeric answers in Python.",
            "Save the first miss and offer a hint.",
            "Let learners self-check written answers.",
        ),
        490,
        148,
        408,
    )
    box(MARGIN, 375, 840, 77, "#E4F1EC")
    para(
        "<b>Tested behavior</b> &nbsp; After a first miss, the hint appears and the answer stays hidden.<br/>"
        "Codex helped implement and test those transitions.",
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
        "Decision 2. Can the test catch a wrong axis?",
    )
    for index, (label, body) in enumerate(
        [
            (
                "Symptom",
                "Row and column softmax gave identical results on the first test input.",
            ),
            (
                "Diagnosis",
                "Each row matched its column, so both used the same logits and denominator.",
            ),
            (
                "Fix and check",
                "With Codex’s help, I chose asymmetric inputs and froze hand-derived targets.",
            ),
        ]
    ):
        y = 146 + index * 78
        para(label, MARGIN, y, 208, 21, ACCENT, bold=True)
        para(body, 271, y, 625, 20)
    para(
        "<b>Result</b> &nbsp; The wrong-axis variant failed 7 checks.<br/>"
        "First mismatch: 1.339523 expected, 1.000000 observed.",
        MARGIN,
        396,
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
        "What we measured and what to test next",
    )
    section(
        "Model checks",
        (
            "Attention agrees with hand-derived values on two fixed inputs.",
            "The storage lab measures one dense FP32 score buffer.",
            "Full-model memory and translation quality need separate tests.",
        ),
        MARGIN,
        148,
        408,
    )
    section(
        "Learning checks",
        (
            "History tracks attempts and confidence.",
            "Learners assess their own prose answers.",
            "Next test: independently score answers to new examples after a delay.",
        ),
        510,
        148,
        390,
    )
    box(MARGIN, 395, 840, 57, "#E4F1EC")
    para(
        "<b>Offline check at 49ece24</b> &nbsp; 66 tests passed",
        78,
        410,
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
