import html
import io
from contextlib import redirect_stdout
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .catalog import PaperSummary, list_papers
from .content import Question, StudyContent
from .errors import PaperLabError
from .prediction import load_experiment_source
from .study import run_demo
from .tutor import (
    continue_tutor,
    current_question,
    list_tutor_sessions,
    load_tutor,
    run_prediction,
    skill_map,
    start_prediction_lab,
    start_tutor,
    submit_answer,
    submit_assessment,
)

MAX_FORM_BYTES = 8_192

FORMULA_MATHML = {
    "scaled_attention": """<math display="block" aria-label="Attention of Q K V equals softmax of Q K transpose over square root d k, times V"><mrow><mi mathvariant="normal">Attention</mi><mo>(</mo><mi>Q</mi><mo>,</mo><mi>K</mi><mo>,</mo><mi>V</mi><mo>)</mo><mo>=</mo><mi mathvariant="normal">softmax</mi><mo>(</mo><mfrac><mrow><mi>Q</mi><msup><mi>K</mi><mi>T</mi></msup></mrow><msqrt><msub><mi>d</mi><mi>k</mi></msub></msqrt></mfrac><mo>)</mo><mi>V</mi></mrow></math>""",
    "masked_attention": """<math display="block" aria-label="masked attention equals softmax of Q K transpose over square root d k plus mask M, times V"><mrow><mi mathvariant="normal">Attention</mi><mo>(</mo><mi>Q</mi><mo>,</mo><mi>K</mi><mo>,</mo><mi>V</mi><mo>)</mo><mo>=</mo><mi mathvariant="normal">softmax</mi><mo>(</mo><mfrac><mrow><mi>Q</mi><msup><mi>K</mi><mi>T</mi></msup></mrow><msqrt><msub><mi>d</mi><mi>k</mi></msub></msqrt></mfrac><mo>+</mo><mi>M</mi><mo>)</mo><mi>V</mi></mrow></math>""",
    "residual_layer_norm": """<math display="block" aria-label="LayerNorm of x plus Sublayer of x"><mrow><mi mathvariant="normal">LayerNorm</mi><mo>(</mo><mi>x</mi><mo>+</mo><mi mathvariant="normal">Sublayer</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>)</mo></mrow></math>""",
    "multi_head": """<math display="block" aria-label="MultiHead equals concatenated heads times W O"><mrow><mi mathvariant="normal">MultiHead</mi><mo>(</mo><mi>Q</mi><mo>,</mo><mi>K</mi><mo>,</mo><mi>V</mi><mo>)</mo><mo>=</mo><mi mathvariant="normal">Concat</mi><mo>(</mo><msub><mi>head</mi><mn>1</mn></msub><mo>,</mo><mo>…</mo><mo>,</mo><msub><mi>head</mi><mi>h</mi></msub><mo>)</mo><msup><mi>W</mi><mi>O</mi></msup></mrow></math>""",
    "feed_forward": """<math display="block" aria-label="FFN of x equals max zero x W 1 plus b 1, times W 2 plus b 2"><mrow><mi mathvariant="normal">FFN</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>=</mo><mi mathvariant="normal">max</mi><mo>(</mo><mn>0</mn><mo>,</mo><mi>x</mi><msub><mi>W</mi><mn>1</mn></msub><mo>+</mo><msub><mi>b</mi><mn>1</mn></msub><mo>)</mo><msub><mi>W</mi><mn>2</mn></msub><mo>+</mo><msub><mi>b</mi><mn>2</mn></msub></mrow></math>""",
    "positional_sine": """<math display="block" aria-label="P E position two i equals sine of position over ten thousand to the two i over d model"><mrow><msub><mi>PE</mi><mrow><mi>pos</mi><mo>,</mo><mn>2</mn><mi>i</mi></mrow></msub><mo>=</mo><mi mathvariant="normal">sin</mi><mo>(</mo><mfrac><mi>pos</mi><msup><mn>10000</mn><mfrac><mrow><mn>2</mn><mi>i</mi></mrow><msub><mi>d</mi><mi>model</mi></msub></mfrac></msup></mfrac><mo>)</mo></mrow></math>""",
    "positional_cosine": """<math display="block" aria-label="P E position two i plus one equals cosine of position over ten thousand to the two i over d model"><mrow><msub><mi>PE</mi><mrow><mi>pos</mi><mo>,</mo><mn>2</mn><mi>i</mi><mo>+</mo><mn>1</mn></mrow></msub><mo>=</mo><mi mathvariant="normal">cos</mi><mo>(</mo><mfrac><mi>pos</mi><msup><mn>10000</mn><mfrac><mrow><mn>2</mn><mi>i</mi></mrow><msub><mi>d</mi><mi>model</mi></msub></mfrac></msup></mfrac><mo>)</mo></mrow></math>""",
    "learning_rate": """<math display="block" aria-label="learning rate equals d model to minus one half times minimum of step to minus one half and step times warmup to minus three halves"><mrow><mi>lrate</mi><mo>=</mo><msubsup><mi>d</mi><mi>model</mi><mrow><mo>−</mo><mn>0.5</mn></mrow></msubsup><mo>·</mo><mi mathvariant="normal">min</mi><mo>(</mo><msup><mi>step</mi><mrow><mo>−</mo><mn>0.5</mn></mrow></msup><mo>,</mo><mi>step</mi><mo>·</mo><msup><mi>warmup</mi><mrow><mo>−</mo><mn>1.5</mn></mrow></msup><mo>)</mo></mrow></math>""",
    "complexity": """<math display="block" aria-label="attention complexity big O n squared d; recurrent complexity big O n d squared"><mrow><msub><mi>C</mi><mi>attn</mi></msub><mo>=</mo><mi>O</mi><mo>(</mo><msup><mi>n</mi><mn>2</mn></msup><mi>d</mi><mo>)</mo><mo>,</mo><mspace width="2em"/><msub><mi>C</mi><mi>rnn</mi></msub><mo>=</mo><mi>O</mi><mo>(</mo><mi>n</mi><msup><mi>d</mi><mn>2</mn></msup><mo>)</mo></mrow></math>""",
    "path_length": """<math display="block" aria-label="self-attention maximum path length big O one; recurrent maximum path length big O n"><mrow><msub><mi>L</mi><mi>attn</mi></msub><mo>=</mo><mi>O</mi><mo>(</mo><mn>1</mn><mo>)</mo><mo>,</mo><mspace width="2em"/><msub><mi>L</mi><mi>rnn</mi></msub><mo>=</mo><mi>O</mi><mo>(</mo><mi>n</mi><mo>)</mo></mrow></math>""",
}


def serve(project_root: Path, host: str = "127.0.0.1", port: int = 8000) -> None:
    server = create_server(project_root, host, port)
    address, selected_port = server.server_address
    print(f"PaperLab: http://{address}:{selected_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPaperLab stopped.")
    finally:
        server.server_close()


def create_server(project_root: Path, host: str, port: int) -> HTTPServer:
    papers = list_papers(project_root)
    papers_by_slug = {paper.slug: paper for paper in papers}
    slugs = set(papers_by_slug)

    class PaperLabHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/":
                self._respond(HTTPStatus.OK, render_index(papers, project_root))
                return
            parts = _path_parts(path)
            if len(parts) == 3 and parts[0] == "tutor" and parts[1] in slugs:
                try:
                    content, session = load_tutor(project_root, parts[1], parts[2])
                except PaperLabError as error:
                    self._paperlab_error(error)
                    return
                self._respond(
                    HTTPStatus.OK,
                    render_tutor(papers_by_slug[parts[1]], content, session, project_root),
                )
                return
            self._respond(HTTPStatus.NOT_FOUND, render_message("Not found", "Unknown page."))

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            parts = _path_parts(path)
            if len(parts) == 2 and parts[0] == "demo" and parts[1] in slugs:
                self._run_demo(parts[1])
                return
            if (
                len(parts) == 4
                and parts[0] == "tutor"
                and parts[1] == "transformer-attention"
                and parts[2] in {"prediction", "masking"}
                and parts[3] == "start"
            ):
                try:
                    experiment_id = (
                        "two-token-mask" if parts[2] == "masking" else "attention-score-storage"
                    )
                    session = start_prediction_lab(
                        project_root, parts[1], experiment_id=experiment_id, surface="web"
                    )
                except PaperLabError as error:
                    self._paperlab_error(error)
                    return
                self._redirect(f"/tutor/{parts[1]}/{session['session_id']}")
                return
            if (
                len(parts) == 3
                and parts[0] == "tutor"
                and parts[1] in slugs
                and parts[2] == "start"
            ):
                try:
                    session = start_tutor(project_root, parts[1], surface="web")
                except PaperLabError as error:
                    self._paperlab_error(error)
                    return
                self._redirect(f"/tutor/{parts[1]}/{session['session_id']}")
                return
            if len(parts) == 4 and parts[0] == "tutor" and parts[1] in slugs:
                self._tutor_action(parts[1], parts[2], parts[3])
                return
            self._respond(
                HTTPStatus.NOT_FOUND,
                render_message("Unknown paper", "No committed paper pack matches that URL."),
            )

        def _run_demo(self, slug: str) -> None:
            output_text, exit_code = execute_demo(project_root, slug)
            status = HTTPStatus.OK if exit_code == 0 else HTTPStatus.UNPROCESSABLE_ENTITY
            self._respond(status, render_result(slug, output_text, exit_code))

        def _tutor_action(self, slug: str, session_id: str, action: str) -> None:
            try:
                if action == "answer":
                    form = self._read_form()
                    submit_answer(
                        project_root,
                        slug,
                        session_id,
                        _form_value(form, "answer"),
                        int(_form_value(form, "confidence")),
                    )
                elif action == "assess":
                    form = self._read_form()
                    submit_assessment(
                        project_root,
                        slug,
                        session_id,
                        _form_value(form, "assessment"),
                    )
                elif action == "continue":
                    continue_tutor(project_root, slug, session_id)
                elif action == "run-experiment":
                    run_prediction(project_root, slug, session_id)
                else:
                    self._respond(
                        HTTPStatus.NOT_FOUND,
                        render_message("Unknown action", "That tutor action does not exist."),
                    )
                    return
            except (PaperLabError, ValueError) as error:
                if isinstance(error, PaperLabError):
                    self._paperlab_error(error)
                else:
                    self._respond(
                        HTTPStatus.BAD_REQUEST,
                        render_message("Invalid form", "The submitted form is incomplete."),
                    )
                return
            self._redirect(f"/tutor/{slug}/{session_id}")

        def _read_form(self) -> dict[str, list[str]]:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise PaperLabError("TUTOR_ANSWER_INVALID", "invalid form length") from error
            if length <= 0 or length > MAX_FORM_BYTES:
                raise PaperLabError("TUTOR_ANSWER_INVALID", "form exceeds the 8 KiB limit")
            try:
                return parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
            except UnicodeDecodeError as error:
                raise PaperLabError("TUTOR_ANSWER_INVALID", "form must be UTF-8") from error

        def _paperlab_error(self, error: PaperLabError) -> None:
            self._respond(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                render_message(error.reason_code, error.message),
            )

        def _redirect(self, location: str) -> None:
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

        def _respond(self, status: HTTPStatus, body: str) -> None:
            payload = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'"
            )
            self.end_headers()
            self.wfile.write(payload)

    return HTTPServer((host, port), PaperLabHandler)


def execute_demo(project_root: Path, slug: str) -> tuple[str, int]:
    output = io.StringIO()
    try:
        with redirect_stdout(output):
            exit_code = run_demo(project_root, slug)
    except PaperLabError as error:
        output.write(f"{error.reason_code}: {error.message}\n")
        exit_code = 2
    return output.getvalue(), exit_code


def render_index(papers: tuple[PaperSummary, ...], project_root: Path | None = None) -> str:
    cards = []
    for paper in papers:
        authors = ", ".join(paper.authors)
        prediction_action = ""
        if paper.slug == "transformer-attention":
            prediction_action = (
                '<form class="inline" method="post" '
                'action="/tutor/transformer-attention/prediction/start">'
                '<button type="submit">Open 128 → 256 prediction lab</button></form>'
                '<form class="inline" method="post" '
                'action="/tutor/transformer-attention/masking/start">'
                '<button type="submit">Open causal masking prediction lab</button></form>'
            )
        cards.append(
            "".join(
                [
                    '<article class="paper">',
                    f"<h2>{html.escape(paper.title)}</h2>",
                    (
                        f'<p class="meta">{html.escape(authors)} · {paper.year} · '
                        f"{html.escape(paper.source_version)}</p>"
                    ),
                    f"<p>{html.escape(paper.supported_claim)}</p>",
                    prediction_action,
                    f'<form class="inline" method="post" action="/tutor/{html.escape(paper.slug, quote=True)}/start">',
                    '<button class="secondary" type="submit">Start varied Socratic quiz</button>',
                    "</form>",
                    f'<form method="post" action="/demo/{html.escape(paper.slug, quote=True)}">',
                    '<button class="secondary" type="submit">Run reviewed replay</button>',
                    "</form>",
                    "</article>",
                ]
            )
        )
    return _page(
        "PaperLab",
        "<header><h1>PaperLab</h1>"
        "<p>One question at a time, then a locked prediction and bounded mechanism check.</p></header>"
        '<main><p class="note">Runs require a clean Git checkout. No network or model is used.</p>'
        + _render_saved_sessions(papers, project_root)
        + "".join(cards)
        + "</main>",
    )


def _render_saved_sessions(papers: tuple[PaperSummary, ...], project_root: Path | None) -> str:
    if project_root is None:
        return ""
    paper_by_slug = {paper.slug: paper for paper in papers}
    sessions = [
        session for paper in papers for session in list_tutor_sessions(project_root, paper.slug)
    ]
    sessions.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
    if not sessions:
        return (
            '<section class="saved"><h2>Saved sessions</h2>'
            '<p class="note">Every web answer is saved locally after submission. '
            "Sessions will appear here and survive server restarts.</p></section>"
        )
    items = []
    for session in sessions[:8]:
        paper = paper_by_slug[session["paper_slug"]]
        attempts = sum(len(response.get("attempts", [])) for response in session["responses"])
        mode = (
            "Prediction lab" if session.get("mode") == "prediction_lab" else "Varied Socratic quiz"
        )
        updated = session.get("updated_at", "").replace("T", " ")[:16] + " UTC"
        items.append(
            '<li class="saved-session">'
            f"<div><strong>{html.escape(paper.title)}</strong><br>"
            f'<span class="meta">{html.escape(mode)} · {attempts} submitted '
            f"{'attempt' if attempts == 1 else 'attempts'} · {html.escape(updated)}</span></div>"
            f'<a class="button-link" href="/tutor/{html.escape(paper.slug, quote=True)}/'
            f'{html.escape(session["session_id"], quote=True)}">Resume</a></li>'
        )
    return (
        '<section class="saved"><h2>Saved sessions</h2>'
        '<p class="note">Saved after every submitted attempt under <code>.paperlab/</code>. '
        "Local only: not pushed to GitHub or backed up automatically.</p>"
        f"<ul>{''.join(items)}</ul></section>"
    )


def render_tutor(
    paper: PaperSummary,
    content: StudyContent,
    session: dict,
    project_root: Path | None = None,
) -> str:
    session_id = session["session_id"]
    base = f"/tutor/{html.escape(paper.slug, quote=True)}/{session_id}"
    question = current_question(content, session)
    progress = min(session["position"] + 1, len(session["question_order"]))
    progress_label = f"question {progress} of {len(session['question_order'])}"
    bank = session.get("question_bank_size")
    if isinstance(bank, int) and bank > len(session["question_order"]):
        progress_label += f" · selected from {bank}-question bank"
    header = (
        '<main><p><a href="/">All papers</a></p>'
        f"<h1>{html.escape(paper.title)}</h1>"
        f'<p class="meta">{html.escape(session["stage"].replace("_", " ").title())} · '
        f"{html.escape(progress_label)}</p>"
        + (
            _render_lab_progress(session)
            if session["stage"] == "prediction_lab"
            else _render_skill_map(content, session)
        )
        + _render_session_history(content, session)
    )
    view = session["view"]
    if view in {"question", "retry"} and question:
        body = _render_question(base, paper.slug, question, session, project_root)
    elif view == "assessment" and question:
        body = _render_assessment(base, question, session)
    elif view == "feedback" and question:
        body = _render_feedback(base, question, session)
    elif view == "experiment_ready" and question:
        body = _render_experiment_ready(base, paper.slug, question, session, project_root)
    elif view == "experiment_result" and question:
        body = _render_experiment_result(base, question, session)
    elif view == "diagnostic_map":
        body = (
            '<section class="panel"><h2>Diagnostic complete</h2>'
            "<p>The map records demonstrated evidence, not a mastery claim. Continue with the "
            "remaining questions; levels rise only after reviewed checks.</p>"
            f'<form method="post" action="{base}/continue"><button type="submit">Begin focused quiz</button></form></section>'
        )
    elif view == "complete":
        if session["diagnostic_count"] == 0:
            body = (
                '<section class="panel"><h2>Prediction lab complete</h2>'
                "<p>You identified the measured quantity, committed a prediction before "
                "execution, and reconciled it with a bounded result.</p>"
                '<p><a href="/">Return to all papers</a></p></section>'
            )
        else:
            body = (
                '<section class="panel"><h2>Quiz complete</h2>'
                "<p>Your responses are saved locally. A new quiz prioritizes questions you have "
                "seen less often while maintaining topic coverage.</p>"
                f'<form class="inline" method="post" action="/tutor/{html.escape(paper.slug, quote=True)}/start">'
                '<button type="submit">Start another varied quiz</button></form>'
                f'<form method="post" action="/demo/{html.escape(paper.slug, quote=True)}">'
                '<button class="secondary" type="submit">Run mechanism evidence check</button></form></section>'
            )
    else:
        body = "<p>This tutor session has an unsupported state.</p>"
    return _page(f"Quiz · {paper.title}", header + body + "</main>")


def _render_question(
    base: str,
    slug: str,
    question: Question,
    session: dict,
    project_root: Path | None,
) -> str:
    response = _response_for(session, question.id)
    retry = session["view"] == "retry" and response
    probe = ""
    if retry:
        first_answer = response["attempts"][-1]["answer"]
        probe = (
            '<aside class="probe"><h3>Try a narrower step</h3>'
            f"<p>{html.escape(response['probe'])}</p>"
            f'<p class="meta">Previous answer: {html.escape(first_answer)}</p></aside>'
        )
    choices = ""
    if question.choices:
        choices = (
            "<fieldset><legend>Answer</legend>"
            + "".join(
                f'<label class="choice"><input required type="radio" name="answer" value="{html.escape(key, quote=True)}"> '
                f"{html.escape(key)}. {html.escape(value)}</label>"
                for key, value in question.choices.items()
            )
            + "</fieldset>"
        )
    else:
        choices = (
            '<label for="answer">Your answer</label>'
            '<textarea id="answer" name="answer" rows="5" maxlength="4000" required></textarea>'
        )
    return (
        f'{probe}<section class="panel"><p class="eyebrow">{html.escape(question.answer_type.replace("_", " "))} · {html.escape(question.difficulty)}</p>'
        f"<h2>{html.escape(question.prompt)}</h2>"
        + _render_formula(question)
        + f'<p class="meta">Source: {html.escape(question.source["section"])} · '
        f"{html.escape(question.source['locator'])}</p>"
        + _render_experiment_code(project_root, slug, question)
        + f'<form method="post" action="{base}/answer">{choices}'
        + _confidence_inputs()
        + '<button type="submit">Submit answer</button></form></section>'
    )


def _render_experiment_ready(
    base: str,
    slug: str,
    question: Question,
    session: dict,
    project_root: Path | None,
) -> str:
    response = _required_response(session, question.id)
    is_storage = question.lab["id"] == "attention-score-storage"
    run_label = (
        "Run 128 and 256 token allocations" if is_storage else "Run with and without the mask"
    )
    unit = "×" if is_storage else ""
    return (
        '<section class="panel"><p class="eyebrow">Prediction locked</p>'
        "<h2>Your answer is recorded. Run the experiment to reveal the result.</h2>"
        f"<p><strong>Your prediction:</strong> {html.escape(response['attempts'][-1]['answer'])}{unit}</p>"
        + _render_experiment_code(project_root, slug, question)
        + f'<form method="post" action="{base}/run-experiment">'
        f'<button type="submit">{run_label}</button></form></section>'
    )


def _render_experiment_result(base: str, question: Question, session: dict) -> str:
    response = _required_response(session, question.id)
    result = response["experiment"]
    if result["experiment"] == "two-token-mask":
        heading = "Observed token 1 output"
        headers = "<th>Run</th><th>Weight on token 1</th><th>Weight on token 2</th><th>Output</th>"
        rows = "".join(
            f"<tr><td>{label}</td><td>{row['weights'][0]:g}</td>"
            f"<td>{row['weights'][1]:g}</td><td>{row['output']:g}</td></tr>"
            for label, row in (
                ("Mask off", result["without_mask"]),
                ("Mask on", result["with_mask"]),
            )
        )
        summary = ""
        boundary = "This measures one attention row for two tokens with equal scores."
        unit = ""
    else:
        heading = "Observed allocation result"
        headers = "<th>Tokens</th><th>FP32 entries</th><th>Bytes</th>"
        rows = "".join(
            f"<tr><td>{run['tokens']}</td><td>{run['entries']:,}</td><td>{run['bytes']:,}</td></tr>"
            for run in result["runs"]
        )
        summary = f'<p class="result"><strong>Observed byte ratio: {result["byte_ratio"]:.2f}×</strong></p>'
        boundary = "This measures one dense FP32 score buffer, excluding the rest of the model."
        unit = "×"
    outcome = (
        "Prediction matched the result"
        if response["objective_passed"]
        else "Prediction differed from the result"
    )
    return (
        f'<section class="panel"><p class="eyebrow">{html.escape(outcome)}</p>'
        f"<h2>{heading}</h2>"
        f"<table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>"
        f"{summary}"
        '<ul class="transcript">'
        f"<li><strong>Your prediction:</strong> {html.escape(response['attempts'][-1]['answer'])}{unit}</li>"
        f"<li><strong>Reviewed answer:</strong> {html.escape(question.reviewed_answer)}</li>"
        f"<li><strong>Why it matters:</strong> {html.escape(question.why_it_matters)}</li>"
        "</ul>"
        f'<p class="note"><strong>Boundary:</strong> {boundary}</p>'
        f'<p class="meta">Executed source: {html.escape(result["source_path"])} · '
        f"SHA-256 {html.escape(result['source_sha256'][:12])}…</p>"
        f'<form method="post" action="{base}/continue"><button type="submit">Finish lab</button></form>'
        "</section>"
    )


def _render_experiment_code(project_root: Path | None, slug: str, question: Question) -> str:
    if not question.lab:
        return ""
    if project_root is None:
        return '<p class="note">Experiment source is available in the paper pack.</p>'
    source = load_experiment_source(project_root, slug, question.lab["id"])
    return (
        '<details class="code" open><summary>Exact code that will run</summary>'
        f'<p class="meta">{html.escape(source.display_path)} · SHA-256 '
        f"{html.escape(source.sha256[:12])}…</p>"
        f"<pre><code>{html.escape(source.text)}</code></pre></details>"
    )


def _render_formula(question: Question) -> str:
    if not question.formula:
        return ""
    formula = question.formula
    mathml = FORMULA_MATHML[formula["id"]]
    pdf_url = f"https://arxiv.org/pdf/1706.03762#page={formula['page']}"
    return (
        '<section class="formula-card"><p class="eyebrow">Formula in the paper</p>'
        f'<div class="math-display">{mathml}</div>'
        f'<p class="formula-citation"><a href="{html.escape(pdf_url, quote=True)}">'
        f"PDF p. {formula['page']} · {html.escape(formula['reference'])}</a></p>"
        "<details><summary>LaTeX source</summary>"
        f"<code>{html.escape(formula['latex'])}</code></details></section>"
    )


def _render_lab_progress(session: dict) -> str:
    step = min(session["position"] + 1, len(session["question_order"]))
    labels = ("Understand the code", "Predict, run, reconcile")
    items = "".join(
        f'<li class="{("current" if index == step else "")}">{index}. {label}</li>'
        for index, label in enumerate(labels, start=1)
    )
    return f'<ol class="lab-progress">{items}</ol>'


def _render_session_history(content: StudyContent, session: dict) -> str:
    responses = session.get("responses", [])
    if not responses:
        return (
            '<p class="meta">This session is saved locally. Each submitted attempt is recorded.</p>'
        )
    questions = {question.id: question for question in content.questions}
    items = []
    for response in responses:
        question = questions.get(response.get("question_id"))
        if question is None:
            continue
        attempts = "".join(
            "<li>"
            f"<strong>Attempt {index}:</strong> {html.escape(attempt['answer'])} "
            f'<span class="meta">(confidence {attempt["confidence"]}/5)</span></li>'
            for index, attempt in enumerate(response.get("attempts", []), start=1)
        )
        reviewed = ""
        if response.get("revealed") and response.get("reviewed_answer"):
            reviewed = (
                '<p class="meta"><strong>Reviewed:</strong> '
                f"{html.escape(response['reviewed_answer'])}</p>"
            )
        items.append(
            '<li class="history-item">'
            f"<strong>{html.escape(question.prompt)}</strong><ul>{attempts}</ul>{reviewed}</li>"
        )
    return (
        f'<details class="session-history"><summary>Saved responses ({len(responses)})</summary>'
        '<p class="meta">This record updates after every submission and survives server restarts.</p>'
        f"<ol>{''.join(items)}</ol></details>"
    )


def _render_assessment(base: str, question: Question, session: dict) -> str:
    response = _required_response(session, question.id)
    return (
        '<section class="panel"><p class="eyebrow">Compare, then judge your answer</p>'
        f"<h2>{html.escape(question.prompt)}</h2>"
        + _render_formula(question)
        + f'<ul class="transcript"><li><strong>Your answer:</strong> {html.escape(response["attempts"][-1]["answer"])}</li>'
        f"<li><strong>Reviewed answer:</strong> {html.escape(question.reviewed_answer)}</li>"
        f"<li><strong>Why it matters:</strong> {html.escape(question.why_it_matters)}</li></ul>"
        f'<form method="post" action="{base}/assess"><fieldset><legend>Self-assessment</legend>'
        + "".join(
            f'<label class="choice"><input required type="radio" name="assessment" value="{value}"> {label}</label>'
            for value, label in (
                ("incorrect", "Incorrect"),
                ("partial", "Partly correct"),
                ("correct", "Correct and independently explained"),
            )
        )
        + '</fieldset><button type="submit">Record assessment</button></form></section>'
    )


def _render_feedback(base: str, question: Question, session: dict) -> str:
    response = _required_response(session, question.id)
    outcome = _response_outcome(response)
    return (
        f'<section class="panel"><p class="eyebrow">{html.escape(outcome)}</p>'
        f"<h2>{html.escape(question.prompt)}</h2>"
        + _render_formula(question)
        + f'<ul class="transcript"><li><strong>Your answer:</strong> {html.escape(response["attempts"][-1]["answer"])}</li>'
        f"<li><strong>Reviewed answer:</strong> {html.escape(question.reviewed_answer)}</li>"
        f"<li><strong>Why it matters:</strong> {html.escape(question.why_it_matters)}</li></ul>"
        f'<form method="post" action="{base}/continue"><button type="submit">Continue</button></form></section>'
    )


def _render_skill_map(content: StudyContent, session: dict) -> str:
    rows = []
    for item in skill_map(content, session):
        solid = "█" * (item["level"] * 2)
        light = "░" * (10 - item["level"] * 2)
        rows.append(
            '<li class="skill">'
            f"<span>{html.escape(item['name'])}</span>"
            f'<code aria-label="level {item["level"]} of 5">{solid}{light}</code>'
            f"<span>{item['level']}/5</span></li>"
        )
    return (
        '<details class="skill-map" open><summary>Evidence map</summary>'
        '<p class="meta">0 untested · 3 one successful check · 4 two checks · 5 edge-case defense</p>'
        f"<ul>{''.join(rows)}</ul></details>"
    )


def _confidence_inputs() -> str:
    options = "".join(
        f'<label><input required type="radio" name="confidence" value="{value}"> {value}</label>'
        for value in range(1, 6)
    )
    return f"<fieldset><legend>Confidence before feedback (1–5)</legend>{options}</fieldset>"


def _response_for(session: dict, question_id: str) -> dict | None:
    return next(
        (
            response
            for response in reversed(session["responses"])
            if response["question_id"] == question_id
        ),
        None,
    )


def _required_response(session: dict, question_id: str) -> dict:
    response = _response_for(session, question_id)
    if response is None:
        raise PaperLabError("TUTOR_SESSION_INVALID", "current question has no response")
    return response


def _response_outcome(response: dict) -> str:
    if response.get("objective_passed") is True:
        return "Objective check: correct"
    if response.get("objective_passed") is False:
        return "Objective check: incorrect after retry"
    return f"Self-assessment: {response.get('self_assessment', 'not recorded')}"


def render_result(slug: str, output: str, exit_code: int) -> str:
    label = "Complete" if exit_code == 0 else "Stopped"
    return _page(
        f"{label} · PaperLab",
        '<main><p><a href="/">All papers</a></p>'
        f"<h1>{label}: {html.escape(slug)}</h1>"
        f"{_render_transcript(output)}</main>",
    )


def render_message(title: str, message: str) -> str:
    return _page(
        title,
        f'<main><p><a href="/">All papers</a></p><h1>{html.escape(title)}</h1>'
        f"<p>{html.escape(message)}</p></main>",
    )


def _render_transcript(output: str) -> str:
    rendered = []
    bullets = []

    def flush_bullets() -> None:
        if bullets:
            rendered.append('<ul class="transcript">' + "".join(bullets) + "</ul>")
            bullets.clear()

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            flush_bullets()
            continue
        if line.startswith("Question ["):
            flush_bullets()
            rendered.append(f"<h2>{html.escape(line)}</h2>")
            continue
        if line == "Execution contract":
            flush_bullets()
            rendered.append("<h2>Execution contract</h2>")
            continue
        if line == "This run does not establish:":
            flush_bullets()
            rendered.append("<h3>This run does not establish</h3>")
            continue
        bullets.append(f"<li>{_render_bullet(line.removeprefix('- '))}</li>")
    flush_bullets()
    return '<div class="demo-output">' + "".join(rendered) + "</div>"


def _render_bullet(line: str) -> str:
    label, separator, value = line.partition(": ")
    if separator and len(label) <= 32:
        return f"<strong>{html.escape(label)}:</strong> {html.escape(value)}"
    return html.escape(line)


def _path_parts(path: str) -> list[str]:
    return [unquote(part) for part in path.strip("/").split("/") if part]


def _form_value(form: dict[str, list[str]], name: str) -> str:
    values = form.get(name)
    if not values or len(values) != 1:
        raise ValueError(f"missing form value: {name}")
    return values[0]


def _page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    :root {{ color-scheme: light; font: 16px/1.55 system-ui, sans-serif; }}
    body {{ margin: 0; color: #161616; background: #fff; }}
    header, main {{ width: min(52rem, calc(100% - 2rem)); margin: 2rem auto; }}
    h1, h2 {{ line-height: 1.2; }}
    h1 {{ margin-bottom: .25rem; }}
    .note, .meta {{ color: #555; }}
    .paper {{ border-top: 1px solid #bbb; padding: 1.25rem 0 1.5rem; }}
    .paper form {{ display: inline-block; margin: .25rem .5rem .25rem 0; }}
    button {{ border: 1px solid #161616; background: #161616; color: #fff;
              padding: .6rem .85rem; font: inherit; cursor: pointer; }}
    button:hover, button:focus {{ background: #fff; color: #161616; }}
    button.secondary {{ background: #fff; color: #161616; }}
    button.secondary:hover, button.secondary:focus {{ background: #161616; color: #fff; }}
    a {{ color: #0645ad; }}
    .saved {{ border: 1px solid #999; margin: 1.5rem 0 2rem; padding: 1rem; }}
    .saved h2 {{ margin-top: 0; }}
    .saved ul {{ list-style: none; margin: 0; padding: 0; }}
    .saved-session {{ align-items: center; border-top: 1px solid #ddd; display: flex;
                      gap: 1rem; justify-content: space-between; padding: .7rem 0; }}
    .button-link {{ border: 1px solid #161616; color: #161616; padding: .4rem .7rem;
                    text-decoration: none; white-space: nowrap; }}
    .button-link:hover, .button-link:focus {{ background: #161616; color: #fff; }}
    .panel {{ border-top: 1px solid #bbb; margin-top: 1.5rem; padding-top: 1rem; }}
    .eyebrow {{ color: #555; font-weight: 650; text-transform: uppercase; letter-spacing: .04em; }}
    textarea {{ box-sizing: border-box; display: block; width: 100%; margin: .4rem 0 1rem;
                border: 1px solid #777; padding: .65rem; font: inherit; }}
    fieldset {{ border: 0; margin: 1rem 0; padding: 0; }}
    legend {{ margin-bottom: .4rem; font-weight: 650; }}
    fieldset > label {{ margin-right: 1rem; }}
    label.choice {{ display: block; margin: .45rem 0; }}
    .probe {{ border-left: 3px solid #161616; margin: 1.5rem 0; padding: .1rem 1rem; }}
    .skill-map {{ border: 1px solid #bbb; margin: 1rem 0; padding: .75rem 1rem; }}
    .skill-map summary {{ cursor: pointer; font-weight: 650; }}
    .skill-map ul {{ list-style: none; padding: 0; }}
    .skill {{ display: grid; grid-template-columns: minmax(7rem, 1fr) auto 2.5rem;
              gap: .75rem; margin: .3rem 0; }}
    .skill code {{ letter-spacing: .03em; }}
    .demo-output {{ border-top: 1px solid #bbb; }}
    .demo-output h2 {{ margin: 1.5rem 0 .5rem; }}
    .demo-output h3 {{ margin: 1rem 0 .25rem; font-size: 1rem; }}
    .transcript {{ margin: .5rem 0 1rem; padding-left: 1.4rem; }}
    .transcript li {{ margin: .35rem 0; }}
    .lab-progress {{ display: flex; gap: .6rem; list-style: none; padding: 0; }}
    .lab-progress li {{ border: 1px solid #aaa; padding: .45rem .7rem; }}
    .lab-progress li.current {{ border-color: #161616; font-weight: 700; }}
    details.code {{ border: 1px solid #bbb; margin: 1rem 0; padding: .75rem; }}
    details.code summary {{ cursor: pointer; font-weight: 700; }}
    pre {{ background: #f5f5f5; border: 1px solid #ddd; max-height: 28rem; overflow: auto;
           padding: .85rem; white-space: pre; }}
    table {{ border-collapse: collapse; margin: 1rem 0; width: 100%; }}
    th, td {{ border: 1px solid #aaa; padding: .55rem; text-align: right; }}
    th:first-child, td:first-child {{ text-align: left; }}
    .result {{ border-left: 3px solid #161616; font-size: 1.2rem; padding: .6rem 1rem; }}
    .formula-card {{ background: #f7f8fa; border: 1px solid #aaa; margin: 1rem 0;
                     padding: .75rem 1rem; }}
    .formula-card .eyebrow {{ margin: 0; }}
    .math-display {{ font-size: 1.25rem; overflow-x: auto; padding: .8rem 0; text-align: center; }}
    .math-display math {{ font-size: 1.3em; }}
    .formula-citation {{ margin: .25rem 0 .6rem; }}
    .formula-card details code {{ display: block; overflow-x: auto; padding: .4rem 0; }}
    .session-history {{ border: 1px solid #bbb; margin: 1rem 0; padding: .75rem 1rem; }}
    .session-history summary {{ cursor: pointer; font-weight: 700; }}
    .history-item {{ margin: .8rem 0; }}
  </style>
</head>
<body>{body}</body>
</html>
"""
