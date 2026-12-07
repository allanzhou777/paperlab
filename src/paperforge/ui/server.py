"""Localhost HTTP server for the offline PaperForge Agent Trace & Diff Workbench."""

from __future__ import annotations

import json
import os
import threading
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..agents.orchestrator import load_run_artifacts, run_paperforge_pipeline
from ..agents.spec_agent import run_spec_agent
from ..agents.state import BudgetTracker
from ..errors import PaperForgeError
from ..llm.cassette import ReplayLLMProvider
from ..llm.live import _resolve_env_or_dotenv, create_live_provider
from ..models import AgentTrajectory, ReproReceipt, VerificationReport
from ..provenance import collect_provenance
from ..verify.benchmarks import discover_benchmarks, load_benchmark
from ..verify.differential import run_single_probe
from ..verify.pipeline import verify_candidate
from ..verify.probes import build_probe_case
from .templates import (
    render_audit_report,
    render_dashboard,
    render_human_gate,
    render_run_inspector,
)


class WorkbenchState:
    """Thread-safe state holding pending Human-Gate runs and recent defect audits."""

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.lock = threading.Lock()
        self.pending_gates: dict[str, dict[str, Any]] = {}
        self.audits: dict[str, tuple[str, str, str, VerificationReport]] = {}


def create_server(
    project_root: Path, *, host: str = "127.0.0.1", port: int = 8000
) -> ThreadingHTTPServer:
    state = WorkbenchState(project_root.resolve())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                if path == "/":
                    html_doc = _handle_dashboard(state)
                    self._send_html(HTTPStatus.OK, html_doc)
                    return
                if path.startswith("/runs/"):
                    run_id = path.removeprefix("/runs/").strip("/")
                    traj, receipt = _resolve_run(state.project_root, run_id)
                    self._send_html(HTTPStatus.OK, render_run_inspector(traj, receipt))
                    return
                if path.startswith("/gate/"):
                    gate_id = path.removeprefix("/gate/").strip("/")
                    with state.lock:
                        gate = state.pending_gates.get(gate_id)
                    if gate is None:
                        self._send_html(HTTPStatus.NOT_FOUND, "<h1>Gate not found</h1>")
                        return
                    self._send_html(
                        HTTPStatus.OK,
                        render_human_gate(gate_id, gate["slug"], gate["extracted_spec"]),
                    )
                    return
                if path.startswith("/audit-view/"):
                    audit_id = path.removeprefix("/audit-view/").strip("/")
                    with state.lock:
                        item = state.audits.get(audit_id)
                    if item is None:
                        self._send_html(HTTPStatus.NOT_FOUND, "<h1>Audit not found</h1>")
                        return
                    slug, filename, source, report = item
                    self._send_html(
                        HTTPStatus.OK, render_audit_report(slug, filename, source, report)
                    )
                    return
                self._send_html(HTTPStatus.NOT_FOUND, "<h1>Not Found</h1>")
            except PaperForgeError as exc:
                self._send_html(
                    HTTPStatus.NOT_FOUND,
                    f"<h1>{_esc_err(exc.code)}</h1><p>{_esc_err(exc.message)}</p>",
                )

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json_body()
                if path == "/api/run":
                    slug = str(body.get("slug", ""))
                    mode = str(body.get("mode", "replay"))
                    if mode == "replay":
                        cass = (
                            state.project_root
                            / "benchmarks"
                            / slug
                            / "cassettes"
                            / "verified_run.jsonl"
                        )
                        replayer = ReplayLLMProvider(cass, strict=True)
                        _, receipt = run_paperforge_pipeline(
                            state.project_root,
                            slug,
                            mode="replay",
                            implementer_provider=replayer,
                            redteam_provider=replayer,
                            cassette_path=str(cass),
                        )
                    elif mode == "live":
                        imp = create_live_provider("fireworks")
                        rt = create_live_provider(
                            "fireworks", "accounts/fireworks/models/qwen3p8-2p4t-a95b"
                        )
                        _, receipt = run_paperforge_pipeline(
                            state.project_root,
                            slug,
                            mode="live",
                            implementer_provider=imp,
                            redteam_provider=rt,
                        )
                    else:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid mode"})
                        return
                    self._send_json(HTTPStatus.OK, {"redirect": f"/runs/{receipt.run_id}"})
                    return

                if path == "/api/start-gated":
                    slug = str(body.get("slug", ""))
                    cass = (
                        state.project_root
                        / "benchmarks"
                        / slug
                        / "cassettes"
                        / "verified_run.jsonl"
                    )
                    bundle = load_benchmark(state.project_root, slug)
                    replayer = ReplayLLMProvider(cass, strict=True)
                    extracted, _ = run_spec_agent(bundle, replayer, BudgetTracker())
                    gate_id = uuid.uuid4().hex[:10]
                    with state.lock:
                        state.pending_gates[gate_id] = {
                            "slug": slug,
                            "cassette": str(cass),
                            "extracted_spec": extracted,
                        }
                    self._send_json(HTTPStatus.OK, {"redirect": f"/gate/{gate_id}"})
                    return

                if path.startswith("/api/gate/") and path.endswith("/decide"):
                    gate_id = path.removeprefix("/api/gate/").removesuffix("/decide").strip("/")
                    with state.lock:
                        gate = state.pending_gates.pop(gate_id, None)
                    if gate is None:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Gate expired or missing"})
                        return
                    approved = bool(body.get("approved", True))
                    replayer = ReplayLLMProvider(Path(gate["cassette"]), strict=True)
                    _, receipt = run_paperforge_pipeline(
                        state.project_root,
                        gate["slug"],
                        mode="replay",
                        implementer_provider=replayer,
                        redteam_provider=replayer,
                        cassette_path=gate["cassette"],
                        approval_callback=lambda _spec: approved,
                    )
                    self._send_json(HTTPStatus.OK, {"redirect": f"/runs/{receipt.run_id}"})
                    return

                if path == "/api/audit-sample":
                    slug = str(body.get("slug", ""))
                    filename = str(body.get("filename", ""))
                    bundle = load_benchmark(state.project_root, slug)
                    bad_dir = (bundle.directory / "bad_implementations").resolve()
                    target = (bad_dir / filename).resolve()
                    if not target.is_relative_to(bad_dir) or not target.is_file():
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Defect file not found"})
                        return
                    source = target.read_text(encoding="utf-8")
                    report = verify_candidate(
                        bundle,
                        source,
                        sandbox_root=state.project_root / ".paperforge" / "sandbox",
                        run_properties=True,
                        run_scaling=True,
                        run_mutations=False,
                    )
                    audit_id = uuid.uuid4().hex[:10]
                    with state.lock:
                        state.audits[audit_id] = (slug, filename, source, report)
                    self._send_json(HTTPStatus.OK, {"redirect": f"/audit-view/{audit_id}"})
                    return

                if path == "/api/probe":
                    run_id = str(body.get("run_id", ""))
                    params = dict(body.get("params") or {})
                    traj, receipt = _resolve_run(state.project_root, run_id)
                    bundle = load_benchmark(state.project_root, receipt.slug)
                    case = build_probe_case(receipt.slug, params)
                    res = run_single_probe(
                        bundle,
                        traj.final_code,
                        case,
                        sandbox_root=state.project_root / ".paperforge" / "sandbox",
                    )
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "probe": res.model_dump(),
                            "meta": case.get("meta", {}),
                        },
                    )
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown API endpoint"})
            except PaperForgeError as exc:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"code": exc.code, "error": exc.message},
                )
            except Exception as exc:  # noqa: BLE001
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(length) if length > 0 else b"{}"
            return dict(json.loads(raw.decode("utf-8")))

        def _send_html(self, status: HTTPStatus, html_doc: str) -> None:
            encoded = html_doc.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    return ThreadingHTTPServer((host, port), Handler)


def serve_workbench(project_root: Path, *, host: str = "127.0.0.1", port: int = 8000) -> None:
    server = create_server(project_root, host=host, port=port)
    print(f"PaperForge Workbench listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def _handle_dashboard(state: WorkbenchState) -> str:
    prov = collect_provenance(state.project_root, require_clean=False)
    benchmarks: list[dict[str, Any]] = []
    for slug in discover_benchmarks(state.project_root):
        bundle = load_benchmark(state.project_root, slug)
        cass = bundle.directory / "cassettes" / "verified_run.jsonl"
        turns = (
            sum(1 for line in cass.read_text(encoding="utf-8").splitlines() if line.strip())
            if cass.is_file()
            else 0
        )
        bad_dir = bundle.directory / "bad_implementations"
        bad_files = sorted(p.name for p in bad_dir.glob("*.py")) if bad_dir.is_dir() else []
        benchmarks.append(
            {
                "slug": slug,
                "paper_title": bundle.spec.paper_title,
                "signature_hint": bundle.spec.signature_hint,
                "has_scaling": bundle.spec.scaling is not None,
                "cassette_turns": turns,
                "bad_implementations": bad_files,
            }
        )

    runs = _list_recent_runs(state.project_root)
    fw_available = bool(
        os.environ.get("FIREWORKS_API_KEY")
        or _resolve_env_or_dotenv("FIREWORKS_API_KEY", "fireworks_api_key")
    )
    return render_dashboard(
        benchmarks,
        runs,
        git_commit=prov.commit,
        git_clean=prov.clean,
        fireworks_available=fw_available,
    )


def _list_recent_runs(project_root: Path) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    runs_dir = project_root / ".paperforge" / "runs"
    if runs_dir.is_dir():
        for entry in sorted(runs_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            receipt_file = entry / "receipt.json"
            if not receipt_file.is_file():
                continue
            try:
                r = ReproReceipt.model_validate_json(receipt_file.read_text(encoding="utf-8"))
            except ValueError:
                continue
            runs.append(
                {
                    "run_id": r.run_id,
                    "slug": r.slug,
                    "mode": r.mode,
                    "verdict": r.verdict,
                    "summary": _summarize_receipt(r),
                    "recorded_at": r.provenance.recorded_at,
                    "href": f"/runs/{r.run_id}",
                }
            )
    return runs[:15]


def _resolve_run(project_root: Path, run_id: str) -> tuple[AgentTrajectory, ReproReceipt]:
    if not run_id or any(c not in "0123456789abcdef" for c in run_id):
        raise PaperForgeError("RUN_NOT_FOUND", f"Invalid run_id '{run_id}'.")
    run_dir = (project_root / ".paperforge" / "runs" / run_id).resolve()
    base = (project_root / ".paperforge" / "runs").resolve()
    if not run_dir.is_relative_to(base):
        raise PaperForgeError("RUN_NOT_FOUND", "Run path escapes .paperforge/runs.")
    return load_run_artifacts(run_dir)


def _summarize_receipt(receipt: ReproReceipt) -> str:
    v = receipt.verification
    parts: list[str] = []
    if v.scaling and v.scaling.candidate_exponent is not None:
        parts.append(
            f"exp={v.scaling.candidate_exponent:.2f} (vs {v.scaling.naive_exponent:.2f})"
        )
    if v.mutations:
        parts.append(f"mut={v.mutations.killed}/{v.mutations.total}")
    if receipt.reason_codes:
        parts.append(",".join(receipt.reason_codes))
    return " | ".join(parts) or (v.differential.summary if v.differential else "")


def _esc_err(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
