"""Multi-agent orchestrator: Spec -> Human Gate -> Implementer -> RedTeam -> Repair -> Receipt."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from ..errors import PaperForgeError
from ..llm.protocol import LLMProvider
from ..models import AgentStep, AgentTrajectory, BudgetConfig, ReproReceipt, VerificationReport
from ..provenance import collect_provenance
from ..verify.benchmarks import load_benchmark
from ..verify.pipeline import verify_candidate
from ..verify.receipt import build_receipt, write_receipt
from .implementer import run_implementer_agent
from .redteam import run_redteam_agent
from .spec_agent import run_spec_agent
from .state import BudgetTracker

HumanApprovalCallback = Callable[[dict[str, Any]], bool]


def run_paperforge_pipeline(
    project_root: Path,
    slug: str,
    *,
    mode: Literal["live", "replay"],
    implementer_provider: LLMProvider,
    redteam_provider: LLMProvider | None = None,
    cassette_path: str | None = None,
    budget_config: BudgetConfig | None = None,
    approval_callback: HumanApprovalCallback | None = None,
    run_mutations_in_final_audit: bool = True,
    require_clean_git: bool = False,
    runs_dir: Path | None = None,
) -> tuple[AgentTrajectory, ReproReceipt]:
    """Execute the full PaperForge multi-agent synthesis & adversarial verification loop."""
    bundle = load_benchmark(project_root, slug)
    provenance = collect_provenance(project_root, require_clean=require_clean_git)
    rt_provider = redteam_provider or implementer_provider
    budget = BudgetTracker(budget_config)
    run_id = uuid.uuid4().hex[:12]

    base_runs_dir = runs_dir or (project_root / ".paperforge" / "runs")
    run_dir = base_runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    sandbox_root = project_root / ".paperforge" / "sandbox"

    all_steps: list[AgentStep] = []
    extracted_spec: dict[str, Any] = {}
    redteam_findings: dict[str, Any] = {}
    final_code = ""
    final_report: VerificationReport | None = None
    human_approved = True
    terminated_reason = "COMPLETED"

    try:
        # 1. SpecAgent
        extracted_spec, spec_steps = run_spec_agent(
            bundle, implementer_provider, budget, step_index_start=len(all_steps)
        )
        all_steps.extend(spec_steps)

        # 2. Human-in-the-Loop Contract Gate
        if approval_callback is not None:
            human_approved = bool(approval_callback(extracted_spec))
        all_steps.append(
            AgentStep(
                step_index=len(all_steps),
                agent_role="human_gate",
                model="human-operator",
                assistant_content=(
                    "Human operator approved extracted mechanism contract."
                    if human_approved
                    else "Human operator rejected extracted mechanism contract."
                ),
            )
        )
        if not human_approved:
            raise PaperForgeError("HUMAN_REJECTED", "Operator rejected mechanism specification.")

        # 3. ImplementerAgent ReAct loop
        final_code, final_report, imp_steps = run_implementer_agent(
            bundle,
            extracted_spec,
            implementer_provider,
            budget,
            max_attempts=5,
            step_index_start=len(all_steps),
            sandbox_root=sandbox_root,
        )
        all_steps.extend(imp_steps)

        # 4. Independent RedTeamAgent (only if we have candidate code)
        if final_code.strip():
            redteam_findings, rt_steps = run_redteam_agent(
                bundle,
                final_code,
                rt_provider,
                budget,
                max_turns=4,
                step_index_start=len(all_steps),
                sandbox_root=sandbox_root,
            )
            all_steps.extend(rt_steps)

            # 5. If RedTeam broke the candidate, trigger targeted Repair Cycle
            if redteam_findings.get("counterexample"):
                cx = redteam_findings["counterexample"]
                feedback = (
                    f"RedTeam rationale: {cx.get('rationale')}\n"
                    f"Params: {json.dumps(cx.get('params'))}\n"
                    f"Reason: {cx.get('reason_code')} — {cx.get('detail')}"
                )
                repaired_code, repair_report, repair_steps = run_implementer_agent(
                    bundle,
                    extracted_spec,
                    implementer_provider,
                    budget,
                    max_attempts=3,
                    step_index_start=len(all_steps),
                    sandbox_root=sandbox_root,
                    initial_code=final_code,
                    repair_feedback=feedback,
                    role_label="repair",
                )
                all_steps.extend(repair_steps)
                if repaired_code.strip():
                    final_code = repaired_code
                    final_report = repair_report

    except PaperForgeError as exc:
        if exc.code in {"BUDGET_EXHAUSTED", "HUMAN_REJECTED"}:
            terminated_reason = exc.code
        else:
            raise

    # 6. Authoritative final 4-layer verification (including AST mutation audit!)
    if final_code.strip():
        final_report = verify_candidate(
            bundle,
            final_code,
            sandbox_root=sandbox_root,
            run_properties=True,
            run_scaling=True,
            run_mutations=run_mutations_in_final_audit,
        )
        (run_dir / "candidate.py").write_text(final_code, encoding="utf-8")
    else:
        final_report = verify_candidate(
            bundle,
            "",
            sandbox_root=sandbox_root,
            run_properties=False,
            run_scaling=False,
            run_mutations=False,
        )

    trajectory = AgentTrajectory(
        run_id=run_id,
        slug=slug,
        mode=mode,
        provider=implementer_provider.provider_name,
        model=implementer_provider.model_name,
        redteam_model=rt_provider.model_name,
        cassette_path=cassette_path,
        human_approved=human_approved,
        extracted_spec_summary=extracted_spec,
        redteam_findings=redteam_findings,
        steps=all_steps,
        total_prompt_tokens=budget.prompt_tokens,
        total_completion_tokens=budget.completion_tokens,
        wall_seconds=round(budget.wall_seconds, 3),
        terminated_reason=terminated_reason,
        final_code=final_code,
    )

    receipt = build_receipt(bundle, trajectory, final_report, provenance)
    receipt, _, _ = write_receipt(receipt, run_dir)
    (run_dir / "trajectory.json").write_text(
        trajectory.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    return trajectory, receipt


def load_run_artifacts(run_dir: Path) -> tuple[AgentTrajectory, ReproReceipt]:
    """Load persisted trajectory.json and receipt.json for inspection or UI rendering."""
    traj_path = run_dir / "trajectory.json"
    receipt_path = run_dir / "receipt.json"
    if not traj_path.is_file() or not receipt_path.is_file():
        raise PaperForgeError("RUN_NOT_FOUND", f"Incomplete run directory: {run_dir}")
    trajectory = AgentTrajectory.model_validate_json(traj_path.read_text(encoding="utf-8"))
    receipt = ReproReceipt.model_validate_json(receipt_path.read_text(encoding="utf-8"))
    return trajectory, receipt
