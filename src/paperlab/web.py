import html
import io
from contextlib import redirect_stdout
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .catalog import PaperSummary, list_papers
from .errors import PaperLabError
from .study import run_demo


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
    slugs = {paper.slug for paper in papers}

    class PaperLabHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if urlparse(self.path).path != "/":
                self._respond(HTTPStatus.NOT_FOUND, render_message("Not found", "Unknown page."))
                return
            self._respond(HTTPStatus.OK, render_index(papers))

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            prefix = "/demo/"
            slug = unquote(path.removeprefix(prefix))
            if not path.startswith(prefix) or "/" in slug or slug not in slugs:
                self._respond(
                    HTTPStatus.NOT_FOUND,
                    render_message("Unknown paper", "No committed paper pack matches that URL."),
                )
                return
            output_text, exit_code = execute_demo(project_root, slug)
            status = HTTPStatus.OK if exit_code == 0 else HTTPStatus.UNPROCESSABLE_ENTITY
            self._respond(status, render_result(slug, output_text, exit_code))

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


def render_index(papers: tuple[PaperSummary, ...]) -> str:
    cards = []
    for paper in papers:
        authors = ", ".join(paper.authors)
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
                    f'<form method="post" action="/demo/{html.escape(paper.slug, quote=True)}">',
                    '<button type="submit">Run reviewed demo</button>',
                    "</form>",
                    "</article>",
                ]
            )
        )
    return _page(
        "PaperLab",
        "<header><h1>PaperLab</h1>"
        "<p>Reviewed questions, a locked prediction, and a bounded mechanism check.</p></header>"
        '<main><p class="note">Runs require a clean Git checkout. No network or model is used.</p>'
        + "".join(cards)
        + "</main>",
    )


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
    button {{ border: 1px solid #161616; background: #161616; color: #fff;
              padding: .6rem .85rem; font: inherit; cursor: pointer; }}
    button:hover, button:focus {{ background: #fff; color: #161616; }}
    a {{ color: #0645ad; }}
    .demo-output {{ border-top: 1px solid #bbb; }}
    .demo-output h2 {{ margin: 1.5rem 0 .5rem; }}
    .demo-output h3 {{ margin: 1rem 0 .25rem; font-size: 1rem; }}
    .transcript {{ margin: .5rem 0 1rem; padding-left: 1.4rem; }}
    .transcript li {{ margin: .35rem 0; }}
  </style>
</head>
<body>{body}</body>
</html>
"""
