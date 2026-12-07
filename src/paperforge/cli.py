"""PaperForge CLI: run live/replay agent synthesis, audit candidates, and launch workbench."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .agents.orchestrator import run_paperforge_pipeline
from .errors import PaperForgeError
from .llm.cassette import CassetteSession, ReplayLLMProvider
from .llm.live import create_live_provider
from .models import BudgetConfig, ReproReceipt
from .verify.benchmarks import discover_benchmarks, load_benchmark
from .verify.pipeline import verify_candidate

console = Console()


def find_project_root(start: Path | None = None) -> Path:
    cur = (start or Path.cwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / "pyproject.toml").is_file() and (candidate / "benchmarks").is_dir():
            return candidate
    return cur


def default_cassette_path(project_root: Path, slug: str) -> Path:
    return project_root / "benchmarks" / slug / "cassettes" / "verified_run.jsonl"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="paperforge",
        description=(
            "Autonomous paper-to-code synthesis, sandboxed repair, and adversarial verification."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List available benchmarks and recorded cassettes.")

    p_audit = sub.add_parser("audit", help="Run 4-layer verifier + AST mutation audit on a file.")
    p_audit.add_argument("slug", help="Benchmark slug (e.g. flash-attention, rope, lora)")
    p_audit.add_argument("file", type=Path, help="Path to candidate Python file")
    p_audit.add_argument("--no-scaling", action="store_true", help="Skip peak-RSS scaling test")
    p_audit.add_argument("--no-mutations", action="store_true", help="Skip AST mutation audit")
    p_audit.add_argument("--json", action="store_true", help="Print JSON report")

    p_run = sub.add_parser("run", help="Run multi-agent synthesis and verification.")
    p_run.add_argument("slug", help="Benchmark slug (e.g. flash-attention, rope, lora)")
    p_run.add_argument("--mode", choices=["live", "replay"], default="replay")
    p_run.add_argument(
        "--provider",
        choices=["fireworks", "openai", "anthropic", "ollama"],
        default="fireworks",
    )
    p_run.add_argument("--model", default=None, help="Primary model for Spec & Implementer")
    p_run.add_argument("--redteam-model", default=None, help="Model for RedTeamAgent")
    p_run.add_argument("--base-url", default=None, help="Override OpenAI-compatible base URL")
    p_run.add_argument("--record", type=Path, default=None, help="Record live turns to JSONL")
    p_run.add_argument("--cassette", type=Path, default=None, help="Cassette path for replay")
    p_run.add_argument(
        "--strict",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Verify request SHA-256 hashes during cassette replay (default: true)",
    )
    p_run.add_argument("--yes", action="store_true", help="Auto-approve Human Spec Gate")
    p_run.add_argument("--require-clean", action="store_true", help="Require clean Git tree")
    p_run.add_argument("--max-steps", type=int, default=12)
    p_run.add_argument("--no-mutations", action="store_true", help="Skip final AST mutation audit")
    p_run.add_argument("--json", action="store_true", help="Output receipt JSON")

    p_serve = sub.add_parser("serve", help="Start the local Agent Trace & Diff Workbench UI.")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    project_root = find_project_root()

    try:
        if args.command == "list":
            return _cmd_list(project_root)
        if args.command == "audit":
            return _cmd_audit(project_root, args)
        if args.command == "run":
            return _cmd_run(project_root, args)
        if args.command == "serve":
            from .ui.server import serve_workbench

            serve_workbench(project_root, host=args.host, port=args.port)
            return 0
    except PaperForgeError as exc:
        console.print(f"[bold red]ERROR [{exc.code}]:[/bold red] {exc.message}")
        return 2

    return 1


def _cmd_list(project_root: Path) -> int:
    table = Table(title="PaperForge Benchmarks")
    table.add_column("Slug", style="cyan")
    table.add_column("Paper")
    table.add_column("Entrypoint", style="green")
    table.add_column("Scaling Check")
    table.add_column("Cassette")

    for slug in discover_benchmarks(project_root):
        bundle = load_benchmark(project_root, slug)
        cass = default_cassette_path(project_root, slug)
        if cass.is_file():
            turns = sum(1 for line in cass.read_text().splitlines() if line.strip())
            cass_status = f"ready ({turns} turns)"
        else:
            cass_status = "missing"
        scaling = (
            f"O(N) <= {bundle.spec.scaling.max_scaling_exponent}" if bundle.spec.scaling else "n/a"
        )
        table.add_row(
            slug,
            bundle.spec.paper_title,
            bundle.spec.required_function,
            scaling,
            cass_status,
        )
    console.print(table)
    return 0


def _cmd_audit(project_root: Path, args: argparse.Namespace) -> int:
    if not args.file.is_file():
        raise PaperForgeError("FILE_NOT_FOUND", f"Candidate file not found: {args.file}")
    bundle = load_benchmark(project_root, args.slug)
    code = args.file.read_text(encoding="utf-8")
    report = verify_candidate(
        bundle,
        code,
        sandbox_root=project_root / ".paperforge" / "sandbox",
        run_properties=True,
        run_scaling=not args.no_scaling,
        run_mutations=not args.no_mutations,
    )
    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        style = "green" if report.verdict == "PASS" else "red"
        mut_str = (
            f"{report.mutations.killed}/{report.mutations.total} killed"
            if report.mutations
            else "skipped"
        )
        diff_str = report.differential.summary if report.differential else "skipped"
        prop_str = report.properties.detail if report.properties else "skipped"
        scale_str = report.scaling.detail if report.scaling else "n/a"
        console.print(
            Panel.fit(
                f"[bold {style}]AUDIT VERDICT: {report.verdict}[/bold {style}]\n"
                f"Reasons: {', '.join(report.reason_codes) or 'NONE'}\n"
                f"Differential: {diff_str}\n"
                f"Properties: {prop_str}\n"
                f"Scaling: {scale_str}\n"
                f"Mutations: {mut_str}",
                title=f"{args.slug} :: {args.file.name}",
            )
        )
    return 0 if report.verdict == "PASS" else 1


def _cmd_run(project_root: Path, args: argparse.Namespace) -> int:
    budget = BudgetConfig(max_steps=args.max_steps)

    if args.mode == "replay":
        cassette_path = args.cassette or default_cassette_path(project_root, args.slug)
        replayer = ReplayLLMProvider(cassette_path, strict=args.strict)
        imp_provider = replayer
        rt_provider = replayer
        cass_label = str(cassette_path)
    else:
        live_imp = create_live_provider(args.provider, args.model, base_url=args.base_url)
        rt_model = args.redteam_model or args.model
        live_rt = create_live_provider(args.provider, rt_model, base_url=args.base_url)
        if args.record is not None:
            session = CassetteSession(args.record)
            imp_provider = session.wrap(live_imp)
            rt_provider = session.wrap(live_rt)
            cass_label = str(args.record)
        else:
            imp_provider = live_imp
            rt_provider = live_rt
            cass_label = None

    def _interactive_gate(spec_summary: dict) -> bool:
        if args.yes or not sys.stdin.isatty():
            return True
        console.print(Panel(str(spec_summary), title="SpecAgent Contract — Human Gate"))
        ans = input("Approve contract and run ImplementerAgent? [Y/n]: ").strip().lower()
        return ans in {"", "y", "yes"}

    trajectory, receipt = run_paperforge_pipeline(
        project_root,
        args.slug,
        mode=args.mode,
        implementer_provider=imp_provider,
        redteam_provider=rt_provider,
        cassette_path=cass_label,
        budget_config=budget,
        approval_callback=_interactive_gate,
        run_mutations_in_final_audit=not args.no_mutations,
        require_clean_git=args.require_clean,
    )

    if args.json:
        print(receipt.model_dump_json(indent=2))
    else:
        _print_receipt_summary(receipt, len(trajectory.steps))
    return 0 if receipt.verdict == "PASS" else 1


def _print_receipt_summary(receipt: ReproReceipt, step_count: int) -> None:
    v = receipt.verification
    style = "bold green" if receipt.verdict == "PASS" else "bold red"
    lines = [
        f"[{style}]VERDICT: {receipt.verdict}[/{style}]  "
        f"(run_id={receipt.run_id}, mode={receipt.mode})",
        f"Git commit: {receipt.provenance.commit[:10]} (clean={receipt.provenance.clean}) | "
        f"Steps: {step_count}",
        f"Differential: {v.differential.summary if v.differential else 'n/a'}",
        f"Properties: {v.properties.detail if v.properties else 'n/a'}",
    ]
    if v.scaling:
        lines.append(f"Scaling: {v.scaling.detail}")
    if v.mutations:
        lines.append(
            f"AST Mutations: {v.mutations.killed}/{v.mutations.total} killed "
            f"({v.mutations.kill_rate * 100:.1f}%)"
        )
    if receipt.reason_codes:
        lines.append(f"Reason codes: {', '.join(receipt.reason_codes)}")
    lines.append(f"Receipt JSON: {receipt.receipt_json_path}")
    lines.append(f"Receipt MD:   {receipt.receipt_markdown_path}")
    console.print(Panel("\n".join(lines), title=f"PaperForge :: {receipt.slug}"))
