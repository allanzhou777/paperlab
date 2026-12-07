"""Build the 6-slide PaperForge CS378 final deck (PDF via ReportLab + PPTX via python-pptx)."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

CODE_COMMIT = "8cd8df051062c66dec5d7a2f02704e9bc6a89ef8"
REPO_URL = "https://github.com/allanzhou777/paperlab"

# Palette matching PaperForge Agent Trace Workbench
BG = "#0B101B"
CARD = "#121928"
CARD2 = "#182235"
BORDER = "#26344F"
TEXT = "#E6EDF7"
MUTED = "#93A4BF"
ACCENT = "#38BDF8"
GREEN = "#22C55E"
RED = "#F43F5E"
AMBER = "#F59E0B"

W, H = 960, 540


def _rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def build_pdf(dest: Path) -> None:
    c = Canvas(str(dest), pagesize=(W, H), invariant=1)
    c.setTitle("PaperForge | CS378 Final Project")
    c.setAuthor("Allan Zhou (az9896)")

    styles = {
        "kicker": ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=HexColor(ACCENT)),
        "title": ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=HexColor(TEXT)),
        "sub": ParagraphStyle("s", fontName="Helvetica", fontSize=12, leading=16, textColor=HexColor(MUTED)),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=HexColor(ACCENT)),
        "h2_amber": ParagraphStyle("h2a", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=HexColor(AMBER)),
        "h2_green": ParagraphStyle("h2g", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=HexColor(GREEN)),
        "h2_red": ParagraphStyle("h2r", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=HexColor(RED)),
        "body": ParagraphStyle("b", fontName="Helvetica", fontSize=11, leading=15, textColor=HexColor(TEXT)),
        "small": ParagraphStyle("sm", fontName="Helvetica", fontSize=9.8, leading=13.5, textColor=HexColor(MUTED)),
        "mono": ParagraphStyle("m", fontName="Courier", fontSize=9.3, leading=13, textColor=HexColor("#CBD5E1")),
    }

    def frame(slide_num: int, title: str, kicker: str = "PAPERFORGE · CS378 AGENTIC SOFTWARE ENGINEERING") -> None:
        c.setFillColor(HexColor(BG))
        c.rect(0, 0, W, H, stroke=0, fill=1)
        c.setFillColor(HexColor(ACCENT))
        c.rect(0, H - 4, W, 4, stroke=0, fill=1)
        draw_p(48, 22, 700, 16, kicker, "kicker")
        draw_p(48, 40, 820, 34, title, "title")
        # Footer
        c.setStrokeColor(HexColor(BORDER))
        c.setLineWidth(0.75)
        c.line(48, 34, W - 48, 34)
        c.setFillColor(HexColor(MUTED))
        c.setFont("Helvetica", 8.5)
        c.drawString(48, 18, f"Allan Zhou (az9896) · {REPO_URL} · code commit {CODE_COMMIT[:10]}")
        c.drawRightString(W - 48, 18, f"{slide_num} / 6")

    def card(x: float, y_top: float, w: float, h: float, fill: str = CARD, border: str = BORDER) -> None:
        c.setFillColor(HexColor(fill))
        c.setStrokeColor(HexColor(border))
        c.setLineWidth(1)
        c.roundRect(x, H - y_top - h, w, h, 8, stroke=1, fill=1)

    def draw_p(x: float, y_top: float, w: float, h: float, text: str, style_key: str) -> None:
        p = Paragraph(text, styles[style_key])
        _, actual_h = p.wrap(w, h)
        p.drawOn(c, x, H - y_top - actual_h)

    # ── SLIDE 1: Title & Overview ──────────────────────────────────────────────
    frame(1, "PaperForge: Autonomous Paper-to-Code Synthesis & Verification")
    card(48, 92, 420, 175)
    draw_p(66, 108, 384, 20, "WHAT WE BUILT", "h2")
    draw_p(
        66, 132, 384, 125,
        "A multi-agent software engineering engine targeting <b>FlashAttention</b> (Dao et al., 2022). "
        "It orchestrates <b>SpecAgent → Human Gate → ImplementerAgent (sandbox repair) → "
        "Independent RedTeamAgent</b>, backed by 4 independent verification layers and SHA-256 VCR cassettes.",
        "body",
    )

    card(492, 92, 420, 175)
    draw_p(510, 108, 384, 20, "WHY WE PIVOTED FROM PAPERLAB v1", "h2_amber")
    draw_p(
        510, 132, 384, 125,
        "Tag <b>v1-study-tool</b> was a deterministic flashcard quiz (45% UI, zero LLMs, toy 2×2 math). "
        "<b>PaperForge</b> replaces the study tool with untrusted LLM code execution, anti-reward-hacking "
        "AST + memory-scaling checks, and multi-model adversarial testing.",
        "body",
    )

    card(48, 286, 864, 195, fill=CARD2)
    draw_p(66, 304, 828, 20, "THE DEMO (100% OFFLINE AFTER uv sync --frozen)", "h2_green")
    draw_p(
        66, 330, 828, 65,
        "<b>1. ./scripts/demo-check</b> — Runs ruff + 15 pytest checks, replays recorded Fireworks turns "
        "under strict SHA-256 verification while live-executing the sandbox, Hypothesis fuzzer, O(N) RSS "
        "profiler, and AST mutator, then proves <b>naive_quadratic.py</b> and <b>cheat_import.py</b> fail.",
        "body",
    )
    draw_p(
        66, 398, 828, 65,
        "<b>2. uv run --offline --no-sync paperforge serve</b> — Opens the local Agent Trace &amp; Diff "
        "Workbench to inspect the live 2-attempt repair diff, O(N) vs. O(N²) RSS chart, AST mutation kill "
        "matrix, Human Spec Gate, defect audits, and live custom sandbox probes.",
        "body",
    )
    c.showPage()

    # ── SLIDE 2: What We Contributed & Architecture ────────────────────────────
    frame(2, "What We Contributed: Architecture & Ownership")
    card(48, 88, 420, 145)
    draw_p(64, 102, 388, 18, "STARTING POINT & REUSE", "h2")
    draw_p(
        64, 124, 388, 100,
        "• Ancestor: <b>v1-study-tool</b> (provenance + clean-tree receipt ideas only; all v1 quiz/study code replaced).<br/>"
        "• Runtime deps: NumPy, Hypothesis, Pydantic, HTTPX, Rich.<br/>"
        "• Live LLMs (Fireworks): <b>deepseek-v4p1-flash</b> (Spec/Imp) + <b>qwen3p8-2p4t-a95b</b> (RedTeam).",
        "small",
    )

    card(492, 88, 420, 145)
    draw_p(508, 102, 388, 18, "AGENT VS. HUMAN OWNERSHIP", "h2_green")
    draw_p(
        508, 124, 388, 100,
        "• <b>Human owns:</b> spec.toml contract, isolated oracle.py, AST anti-cheat policy, RSS scaling thresholds, and Human Spec Gate.<br/>"
        "• <b>Agents own:</b> spec extraction, candidate FlashAttention synthesis, iterative sandbox repair, and independent Red-Team probing.",
        "small",
    )

    # Flow Diagram Card
    card(48, 250, 864, 232, fill=CARD2)
    draw_p(64, 264, 832, 20, "MULTI-AGENT + 4-LAYER VERIFICATION PIPELINE", "h2")

    nodes = [
        (66, 302, 132, 68, "1. SpecAgent", "Extracts equations\n& edge cases", ACCENT),
        (222, 302, 126, 68, "2. Human Gate", "Approve or reject\ncontract", AMBER),
        (372, 302, 152, 68, "3. Implementer", "ReAct loop + diffs\ninside sandbox", ACCENT),
        (548, 302, 160, 68, "4. 4-Layer Verifier", "AST, Oracle, Hyp,\nO(N) RSS Scaling", GREEN),
        (732, 302, 160, 68, "5. RedTeam + Receipt", "Separate LLM probes\n+ AST Mutator", RED),
    ]
    for nx, ny, nw, nh, ntitle, ndesc, ncol in nodes:
        card(nx, ny, nw, nh, fill=CARD, border=ncol)
        c.setFillColor(HexColor(ncol))
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(nx + 10, H - ny - 22, ntitle)
        c.setFillColor(HexColor(MUTED))
        c.setFont("Helvetica", 9)
        for li, line in enumerate(ndesc.split("\n")):
            c.drawString(nx + 10, H - ny - 39 - li * 13, line)

    # Arrows
    c.setStrokeColor(HexColor(MUTED))
    c.setLineWidth(1.5)
    for ax1, ax2 in [(198, 222), (348, 372), (524, 548), (708, 732)]:
        ymid = H - 302 - 34
        c.line(ax1, ymid, ax2, ymid)
        c.line(ax2 - 5, ymid + 4, ax2, ymid)
        c.line(ax2 - 5, ymid - 4, ax2, ymid)

    draw_p(
        66, 392, 828, 76,
        "<b>Hard Isolation Invariant:</b> <code>oracle.py</code> is never imported inside the sandbox; "
        "<code>executor.py</code> runs <code>python -I</code> with scrubbed env (zero API keys), "
        "<code>RLIMIT_CPU/FSIZE/NOFILE</code>, a 50ms RSS OOM watchdog, and strict non-finite JSON rejection.",
        "body",
    )
    c.showPage()

    # ── SLIDE 3: Decision 1 (Empirical RSS Scaling) ────────────────────────────
    frame(3, "Decision 1: Empirical Subprocess Peak-RSS vs. tracemalloc")
    card(48, 92, 430, 388)
    draw_p(66, 108, 394, 18, "CHOICE & ALTERNATIVE", "h2")
    draw_p(
        66, 128, 394, 72,
        "<b>Chose:</b> Fresh child-subprocess peak <code>ru_maxrss</code> across N ∈ [1024, 2048, 3072, 4096] "
        "(Darwin bytes vs. Linux KiB normalized).<br/>"
        "<b>Rejected:</b> Python <code>tracemalloc</code> (blind to NumPy C malloc) and single-process RSS (monotonically latched).",
        "small",
    )
    draw_p(66, 212, 394, 18, "CHANGE & OBSERVED RESULT", "h2_green")
    draw_p(
        66, 232, 394, 108,
        "Exact dense attention (<code>naive_quadratic.py</code>) passed all 6 differential cases and 16 Hypothesis "
        "draws, yet spiked to <b>442.5 MB (exponent 1.86)</b> at N=4096. Our tiled FlashAttention candidate stayed "
        "at <b>9.8 MB (exponent 0.29)</b> — a <b>45× memory reduction</b>.",
        "small",
    )
    draw_p(66, 350, 394, 18, "OUR RESPONSE & EVIDENCE", "h2_amber")
    draw_p(
        66, 370, 394, 96,
        "Made empirical RSS scaling a hard gate (<code>SCALING_VIOLATION</code> if exp &gt; 1.25 or delta &gt; 35 MB).<br/>"
        "<b>Evidence:</b> <code>docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md</code>, "
        "<code>reports/reference/flash-attention-naive-rejected.json</code>.",
        "small",
    )

    # Vector Peak-RSS Comparison Chart on right
    card(498, 92, 414, 388, fill=CARD2)
    draw_p(516, 108, 378, 20, "MEASURED PEAK RSS DELTA (N=1024..4096)", "h2")
    gx, gy, gw, gh = 532, 392, 360, 232  # reportlab bottom-left origin for plot!
    c.setStrokeColor(HexColor(BORDER))
    c.setLineWidth(1)
    c.rect(gx, gy - gh, gw, gh, stroke=1, fill=0)

    ns = [1024, 2048, 3072, 4096]
    naive_mb = [33.7, 116.6, 252.7, 442.5]
    tiled_mb = [6.5, 7.7, 8.8, 9.8]
    max_mb = 480.0

    def px(n_val: int) -> float:
        return gx + 22 + ((n_val - 1024) / (4096 - 1024)) * (gw - 44)

    def py(mb_val: float) -> float:
        return (gy - gh) + 12 + (mb_val / max_mb) * (gh - 28)

    # 35 MB cap dashed line
    cap_y = py(35.0)
    c.setStrokeColor(HexColor(AMBER))
    c.setDash(4, 3)
    c.line(gx, cap_y, gx + gw, cap_y)
    c.setDash()
    c.setFillColor(HexColor(AMBER))
    c.setFont("Helvetica", 8.5)
    c.drawRightString(gx + gw - 6, cap_y + 4, "O(N) cap (35 MB)")

    # Naive curve
    c.setStrokeColor(HexColor(RED))
    c.setLineWidth(2.4)
    for i in range(len(ns) - 1):
        c.line(px(ns[i]), py(naive_mb[i]), px(ns[i + 1]), py(naive_mb[i + 1]))
    for n_v, mb_v in zip(ns, naive_mb, strict=True):
        c.setFillColor(HexColor(RED))
        c.circle(px(n_v), py(mb_v), 4, stroke=0, fill=1)
        c.setFont("Courier-Bold", 8.5)
        x_off = -16 if n_v == 4096 else (-8 if n_v == 3072 else 0)
        c.drawCentredString(px(n_v) + x_off, py(mb_v) + 9, f"{mb_v:.1f}M")

    # Tiled curve
    c.setStrokeColor(HexColor(GREEN))
    c.setLineWidth(2.4)
    for i in range(len(ns) - 1):
        c.line(px(ns[i]), py(tiled_mb[i]), px(ns[i + 1]), py(tiled_mb[i + 1]))
    for n_v, mb_v in zip(ns, tiled_mb, strict=True):
        c.setFillColor(HexColor(GREEN))
        c.circle(px(n_v), py(mb_v), 4, stroke=0, fill=1)
        c.setFont("Courier-Bold", 8.5)
        c.drawCentredString(px(n_v), py(mb_v) - 13, f"{mb_v:.1f}M")

    # X axis labels & legend
    c.setFillColor(HexColor(MUTED))
    c.setFont("Courier", 8.5)
    for n_v in ns:
        c.drawCentredString(px(n_v), gy - gh - 14, f"N={n_v}")
    c.setFillColor(HexColor(RED))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(gx + 10, gy - 18, "Naive O(N^2) (exp = 1.85 -> FAIL)")
    c.setFillColor(HexColor(GREEN))
    c.drawString(gx + 10, gy - 33, "Tiled O(N) (exp = 0.29 -> PASS)")
    c.showPage()

    # ── SLIDE 4: Decision 2 (Strict VCR Cassettes & Multi-Model Repair) ────────
    frame(4, "Decision 2: Strict SHA-256 VCR Cassettes & Multi-Model Repair")
    card(48, 92, 430, 388)
    draw_p(66, 108, 394, 18, "CHOICE & ALTERNATIVE", "h2")
    draw_p(
        66, 128, 394, 72,
        "<b>Chose:</b> Content-addressed JSONL cassettes (<code>--strict</code> SHA-256 request verification) "
        "wrapping Fireworks live calls (<code>deepseek-v4p1-flash</code> + <code>qwen3p8-2p4t-a95b</code>).<br/>"
        "<b>Rejected:</b> Removing LLMs (<code>v1-study-tool</code>) or depending on live network during grading.",
        "small",
    )
    draw_p(66, 212, 394, 18, "REAL OBSERVED LIVE REPAIR", "h2_green")
    draw_p(
        66, 232, 394, 108,
        "Attempt 1 crashed in the sandbox (<code>COMMAND_FAILED</code>) because it assumed <code>v.shape[1] == d</code> "
        "when tested on our asymmetric <code>dv=7</code> fixture. Attempt 2 patched <code>dv = v.shape[1]</code>, then "
        "survived 11 Red-Team probes and <code>6/8</code> AST mutations.",
        "small",
    )
    draw_p(66, 350, 394, 18, "OUR RESPONSE & EVIDENCE", "h2_amber")
    draw_p(
        66, 370, 394, 96,
        "All Python execution, Hypothesis fuzzing, RSS scaling, and AST mutants still run <b>live</b> during replay.<br/>"
        "<b>Evidence:</b> <code>docs/decisions/03-deterministic-cassette-replay-and-live-repair.md</code>, "
        "<code>tests/e2e/test_replay_e2e.py</code>.",
        "small",
    )

    card(498, 92, 414, 388, fill=CARD2)
    draw_p(516, 108, 378, 18, "ACTUAL RECORDED ATTEMPT 1 -> 2 DIFF", "h2")
    card(516, 134, 378, 186, fill="#070B14", border=BORDER)
    diff_lines = [
        ("@@ -12,18 +12,19 @@", ACCENT),
        (" if k.shape[0] != N or v.shape[0] != N:", TEXT),
        ("     raise ValueError('row mismatch')", TEXT),
        ("-if k.shape[1] != d or v.shape[1] != d:", RED),
        ("-    raise ValueError('dim mismatch')", RED),
        ("+if k.shape[1] != d:", GREEN),
        ("+    raise ValueError('q/k dim mismatch')", GREEN),
        ("+dv = v.shape[1]", GREEN),
        (" scale = 1.0 / math.sqrt(d)", TEXT),
        ("-O = np.zeros((N, d), dtype=np.float64)", RED),
        ("+O = np.zeros((N, dv), dtype=np.float64)", GREEN),
    ]
    c.setFont("Courier", 8.6)
    for idx, (dl, col) in enumerate(diff_lines):
        c.setFillColor(HexColor(col))
        c.drawString(526, H - 154 - idx * 15, dl)

    draw_p(516, 336, 378, 18, "INDEPENDENT RED-TEAM & MUTATOR AUDIT", "h2_green")
    draw_p(
        516, 358, 378, 110,
        "• <b>qwen3p8-2p4t-a95b</b> (zero Implementer context) probed N=1, N=37%8, dv=32, block_size=1, logit_scale=500.<br/>"
        "• <b>AST Mutator</b> auto-generated 8 semantic mutants (<code>DivToMult</code>, <code>FlipCompareOp</code>, "
        "<code>SubToAdd</code>, <code>CorruptAxis</code>) and killed <b>6/8 (75%)</b>.<br/>"
        "• Tampering with <code>request_sha256</code> aborts with <code>CASSETTE_MISMATCH</code>.",
        "small",
    )
    c.showPage()

    # ── SLIDE 5: Debugging Story ───────────────────────────────────────────────
    frame(5, "Debugging Story: NaN Masking & Strict Replay Drift")
    card(48, 92, 420, 180)
    draw_p(66, 108, 384, 18, "1. SYMPTOM", "h2_red")
    draw_p(
        66, 130, 384, 130,
        "• <b>Bug A:</b> Testing <code>naive_causal_nan.py</code> (-inf - (-inf) = NaN on causal upper tiles) "
        "reported generic <code>COMMAND_FAILED</code> instead of <code>NON_FINITE_OUTPUT</code>.<br/>"
        "• <b>Bug B:</b> Replaying <code>flash-attention</code> failed Turn 2 with "
        "<code>CASSETTE_MISMATCH (543237df vs 345bb5c9)</code>.",
        "small",
    )

    card(492, 92, 420, 180)
    draw_p(510, 108, 384, 18, "2. FINDING THE CAUSE", "h2_amber")
    draw_p(
        510, 130, 384, 130,
        "• <b>Bug A:</b> <code>json.dumps(payload, allow_nan=False)</code> inside the sandbox batch harness "
        "threw <code>ValueError</code> before writing <code>result.json</code>.<br/>"
        "• <b>Bug B:</b> Attempt 1's traceback leaked the ephemeral <code>.paperforge/sandbox/run_&lt;uuid&gt;/</code> "
        "path into LLM history, and JSON dict keys weren't sorted.",
        "small",
    )

    card(48, 290, 420, 190)
    draw_p(66, 306, 384, 18, "3. FIX IMPLEMENTED", "h2")
    draw_p(
        66, 328, 384, 140,
        "• Added per-case <code>allow_nan=False</code> guard in <code>verify/differential.py</code> emitting "
        "<code>__non_finite__</code> markers cleanly (while keeping <code>executor.py</code> strict JSON rejection).<br/>"
        "• Added <code>_sanitize_for_llm()</code> path normalization + <code>sort_keys=True</code> in "
        "<code>agents/implementer.py</code> &amp; <code>redteam.py</code>.",
        "small",
    )

    card(492, 290, 420, 190, fill=CARD2)
    draw_p(510, 306, 384, 18, "4. CHECK & VERIFIED RESULT", "h2_green")
    draw_p(
        510, 328, 384, 140,
        "• Re-ran <code>tests/verification/test_oracles_and_mutants.py</code>: <code>naive_causal_nan.py</code> "
        "now fails cleanly with <code>NON_FINITE_OUTPUT</code>.<br/>"
        "• Re-recorded and ran <code>tests/e2e/test_replay_e2e.py</code>: strict SHA-256 replay passes 100% offline "
        "with live sandbox/scaling execution.<br/>"
        "• Also switched macOS memory capping to a 50ms RSS watchdog (Linux keeps <code>RLIMIT_AS</code>).",
        "small",
    )
    c.showPage()

    # ── SLIDE 6: What Remains ──────────────────────────────────────────────────
    frame(6, "What Remains: Honest Scope & Next Steps")
    card(48, 92, 864, 118)
    draw_p(66, 108, 828, 18, "A CASE WE CANNOT HANDLE", "h2_amber")
    draw_p(
        66, 130, 828, 70,
        "• <b>GPU SRAM Kernel Speedup &amp; Training:</b> PaperForge verifies mathematical correctness, extreme-logit "
        "stability, and host CPU NumPy <code>O(N)</code> RSS memory scaling. It cannot compile CUDA/Triton kernels "
        "or measure GPU HBM bandwidth and end-to-end Transformer training throughput.",
        "body",
    )

    card(48, 226, 864, 118)
    draw_p(66, 242, 828, 18, "WHAT OUR CHECKS DO NOT ESTABLISH", "h2_red")
    draw_p(
        66, 264, 828, 70,
        "• <b>Hardened VM Security &amp; Live Variance:</b> Subprocess <code>python -I</code> + AST guard + "
        "<code>RLIMIT_*</code> stops accidental reward-hacking and secret leakage, not zero-day CPython exploits. "
        "Cassette replay proves verifier determinism on recorded turns, not zero variance across unseen live seeds.",
        "body",
    )

    card(48, 360, 864, 118, fill=CARD2)
    draw_p(66, 376, 828, 18, "NEXT EXPERIMENT / EXTENSION", "h2_green")
    draw_p(
        66, 398, 828, 70,
        "• Swap <code>sandbox/executor.py</code> onto a rootless Linux Docker/seccomp container for hostile "
        "multi-tenant isolation, and add an automated backward-pass <code>gradcheck</code> oracle for tiled "
        "FlashAttention backward recomputation.",
        "body",
    )
    c.showPage()
    c.save()


def build_pptx(dest: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def add_slide(title: str, cards: list[tuple[float, float, float, float, str, str, str]], notes: str) -> None:
        slide = prs.slides.add_slide(blank)
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = _rgb(BG)

        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
        bar.fill.solid()
        bar.fill.fore_color.rgb = _rgb(ACCENT)
        bar.line.fill.background()

        tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.28), Inches(12.0), Inches(0.9))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        r0 = p0.add_run()
        r0.text = "PAPERFORGE · CS378 AGENTIC SOFTWARE ENGINEERING"
        r0.font.size = Pt(11)
        r0.font.bold = True
        r0.font.color.rgb = _rgb(ACCENT)
        p1 = tf.add_paragraph()
        r1 = p1.add_run()
        r1.text = title
        r1.font.size = Pt(26)
        r1.font.bold = True
        r1.font.color.rgb = _rgb(TEXT)

        for x, y, w, h, heading, body, hcol in cards:
            rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
            rect.fill.solid()
            rect.fill.fore_color.rgb = _rgb(CARD)
            rect.line.color.rgb = _rgb(BORDER)
            ct = rect.text_frame
            ct.word_wrap = True
            ct.margin_left = Inches(0.22)
            ct.margin_right = Inches(0.22)
            ct.margin_top = Inches(0.18)
            hp = ct.paragraphs[0]
            hr = hp.add_run()
            hr.text = heading
            hr.font.size = Pt(14)
            hr.font.bold = True
            hr.font.color.rgb = _rgb(hcol)
            bp = ct.add_paragraph()
            bp.space_before = Pt(6)
            br = bp.add_run()
            br.text = body
            br.font.size = Pt(13)
            br.font.color.rgb = _rgb(TEXT)

        ft = slide.shapes.add_textbox(Inches(0.65), Inches(6.95), Inches(12.0), Inches(0.35))
        fp = ft.text_frame.paragraphs[0]
        fr = fp.add_run()
        fr.text = f"Allan Zhou (az9896) · {REPO_URL} · code commit {CODE_COMMIT[:10]}"
        fr.font.size = Pt(10)
        fr.font.color.rgb = _rgb(MUTED)

        slide.notes_slide.notes_text_frame.text = notes

    add_slide(
        "PaperForge: Autonomous Paper-to-Code Synthesis & Verification",
        [
            (0.65, 1.35, 5.85, 2.45, "WHAT WE BUILT",
             "Multi-agent engine targeting FlashAttention (Dao et al., 2022):\n"
             "SpecAgent -> Human Gate -> ImplementerAgent (sandbox repair) -> Independent RedTeamAgent, "
             "backed by 4 independent verification layers and SHA-256 VCR cassettes.", ACCENT),
            (6.8, 1.35, 5.85, 2.45, "WHY WE PIVOTED FROM PAPERLAB v1",
             "Tag v1-study-tool was a deterministic flashcard quiz (45% UI, zero LLMs, toy 2x2 math). "
             "PaperForge executes untrusted LLM code inside a hardened sandbox and proves O(N) memory scaling.", AMBER),
            (0.65, 4.05, 12.0, 2.65, "THE DEMO (100% OFFLINE AFTER uv sync --frozen)",
             "1. ./scripts/demo-check — Runs ruff + 15 pytest checks, strict offline FlashAttention replay "
             "(PASS, exp=0.28 vs 1.85), and rejects naive_quadratic.py + cheat_import.py.\n"
             "2. uv run --offline --no-sync paperforge serve — Local Agent Trace & Diff Workbench UI.", GREEN),
        ],
        "Open with the direct pivot from v1-study-tool to PaperForge and run ./scripts/demo-check.",
    )
    add_slide(
        "What We Contributed: Architecture & Ownership",
        [
            (0.65, 1.35, 5.85, 2.2, "STARTING POINT & REUSE",
             "Replaced v1-study-tool completely (retaining only provenance/receipt discipline).\n"
             "Runtime: NumPy, Hypothesis, Pydantic, HTTPX, Rich.\n"
             "Live LLMs: Fireworks deepseek-v4p1-flash + qwen3p8-2p4t-a95b.", ACCENT),
            (6.8, 1.35, 5.85, 2.2, "HUMAN VS. AGENT BOUNDARY",
             "Human owns: spec.toml contract, isolated oracle.py, AST anti-cheat guard, RSS thresholds, and Human Spec Gate.\n"
             "Agents own: spec extraction, FlashAttention synthesis, iterative repair, and Red-Team probing.", GREEN),
            (0.65, 3.8, 12.0, 2.9, "PIPELINE & HARD ISOLATION INVARIANT",
             "SpecAgent -> Human Gate -> ImplementerAgent <-> [AST Guard + python -I Sandbox + 4-Layer Verifier] -> RedTeamAgent -> ReproReceipt.\n\n"
             "oracle.py never enters the sandbox; parent API keys are scrubbed; 50ms RSS watchdog + RLIMIT_* kill runaway processes.", ACCENT),
        ],
        "Walk through the separation of human-owned verification policy from untrusted agent synthesis.",
    )
    add_slide(
        "Decision 1: Empirical Subprocess Peak-RSS vs. tracemalloc",
        [
            (0.65, 1.35, 5.85, 2.5, "CHOICE & ALTERNATIVE",
             "Chose fresh child-subprocess peak ru_maxrss across N in [1024, 2048, 3072, 4096] "
             "(Darwin bytes vs. Linux KiB normalized).\n"
             "Rejected Python tracemalloc (misses NumPy C malloc) and single-process RSS.", ACCENT),
            (6.8, 1.35, 5.85, 2.5, "OBSERVED EVIDENCE (45x MEMORY GAP)",
             "naive_quadratic.py passed all 6 differential cases and 16 Hypothesis checks, yet spiked to 442.5 MB "
             "(exp=1.86) at N=4096.\nTiled FlashAttention stayed at 9.8 MB (exp=0.29).", GREEN),
            (0.65, 4.05, 12.0, 2.65, "OUR RESPONSE & REGRESSION EVIDENCE",
             "Enforced empirical O(N) RSS scaling as a hard verification gate (SCALING_VIOLATION if exp > 1.25 or delta > 35 MB).\n"
             "Artifacts: docs/decisions/01-empirical-rss-scaling-vs-tracemalloc.md and reports/reference/flash-attention-naive-rejected.json.", AMBER),
        ],
        "Explain why mathematical correctness alone allows quadratic reward-hacking and how subprocess RSS catches it.",
    )
    add_slide(
        "Decision 2: Strict SHA-256 VCR Cassettes & Multi-Model Repair",
        [
            (0.65, 1.35, 5.85, 2.5, "CHOICE & ALTERNATIVE",
             "Chose content-addressed JSONL cassettes (--strict SHA-256 request verification) wrapping live Fireworks "
             "runs (deepseek-v4p1-flash + qwen3p8-2p4t-a95b) instead of cutting LLMs completely.", ACCENT),
            (6.8, 1.35, 5.85, 2.5, "REAL LIVE REPAIR + RED-TEAMING",
             "Attempt 1 assumed v.shape[1] == d and crashed on our asymmetric dv=7 fixture (COMMAND_FAILED). "
             "Attempt 2 patched dv = v.shape[1], survived 11 qwen3p8 Red-Team probes, and killed 6/8 AST mutants.", GREEN),
            (0.65, 4.05, 12.0, 2.65, "OUR RESPONSE & REGRESSION EVIDENCE",
             "All Python execution, Hypothesis fuzzing, RSS scaling, and AST mutations still run LIVE during replay.\n"
             "Artifacts: docs/decisions/03-deterministic-cassette-replay-and-live-repair.md and tests/e2e/test_replay_e2e.py.", AMBER),
        ],
        "Show the real Attempt 1 -> Attempt 2 repair diff in the Workbench UI and explain strict cassette hashing.",
    )
    add_slide(
        "Debugging Story: NaN Masking & Strict Replay Drift",
        [
            (0.65, 1.35, 5.85, 2.5, "SYMPTOM",
             "1. naive_causal_nan.py (-inf - (-inf) = NaN) reported generic COMMAND_FAILED instead of NON_FINITE_OUTPUT.\n"
             "2. Strict flash-attention replay failed Turn 2 with CASSETTE_MISMATCH.", RED),
            (6.8, 1.35, 5.85, 2.5, "ROOT CAUSE",
             "1. json.dumps(..., allow_nan=False) in batch harness raised ValueError before writing result.json.\n"
             "2. Traceback leaked ephemeral .paperforge/sandbox/run_<uuid>/ path into LLM history; dict keys weren't sorted.", AMBER),
            (0.65, 4.05, 12.0, 2.65, "FIX & VERIFICATION",
             "Added per-case __non_finite__ marker in differential.py plus _sanitize_for_llm() and sort_keys=True in agent feedback.\n"
             "Verified: naive_causal_nan.py fails with NON_FINITE_OUTPUT; strict replay passes 100% offline.", GREEN),
        ],
        "Walk through both real defects surfaced by our own verification tests and how they were fixed.",
    )
    add_slide(
        "What Remains: Honest Scope & Next Steps",
        [
            (0.65, 1.35, 12.0, 1.6, "A CASE WE CANNOT HANDLE",
             "GPU SRAM Kernel Throughput & Full Training: PaperForge verifies CPU NumPy mathematical equivalence, "
             "stability, and host RSS O(N) scaling—not CUDA/Triton kernel latency or end-to-end Transformer training.", AMBER),
            (0.65, 3.15, 12.0, 1.6, "WHAT OUR CHECKS DO NOT ESTABLISH",
             "Hardened VM Security & Live Variance: python -I + AST guard + RLIMIT_* stops accidental reward-hacking "
             "and secret leaks, not adversarial CPython exploits. Replay verifies recorded turns, not live multi-seed variance.", RED),
            (0.65, 4.95, 12.0, 1.6, "NEXT EXPERIMENT",
             "Swap executor.py onto a Linux Docker/seccomp backend and add a backward-pass gradcheck oracle for FlashAttention recomputation.", GREEN),
        ],
        "Close with honest scientific and security boundaries before live Q&A.",
    )

    prs.save(str(dest))


if __name__ == "__main__":
    slides_dir = Path(__file__).resolve().parent
    build_pdf(slides_dir / "paperforge-final.pdf")
    build_pptx(slides_dir / "paperforge-final.pptx")
    print("Built slides/paperforge-final.pdf and slides/paperforge-final.pptx")
