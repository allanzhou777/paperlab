"""Provenance-bound JSON and Markdown ReproReceipt generator."""

from __future__ import annotations

from pathlib import Path

from ..models import AgentTrajectory, Provenance, ReproReceipt, VerificationReport
from ..provenance import sha256_file, sha256_text
from .benchmarks import BenchmarkBundle


def build_receipt(
    bundle: BenchmarkBundle,
    trajectory: AgentTrajectory,
    verification: VerificationReport,
    provenance: Provenance,
) -> ReproReceipt:
    """Assemble a complete ReproReceipt from trajectory, verification, and provenance."""
    spec_path = bundle.directory / "spec.toml"
    oracle_path = bundle.directory / "oracle.py"
    excerpt_path = bundle.directory / "paper_excerpt.md"

    traj_json = trajectory.model_dump_json()
    hashes = {
        "spec_sha256": sha256_file(spec_path),
        "oracle_sha256": sha256_file(oracle_path),
        "excerpt_sha256": sha256_file(excerpt_path),
        "candidate_sha256": verification.code_sha256,
        "trajectory_sha256": sha256_text(traj_json),
    }

    traj_summary = {
        "steps": len(trajectory.steps),
        "implementer_attempts": sum(
            1 for s in trajectory.steps if s.agent_role in {"implementer", "repair"}
        ),
        "redteam_turns": sum(1 for s in trajectory.steps if s.agent_role == "redteam"),
        "human_approved": trajectory.human_approved,
        "provider": trajectory.provider,
        "model": trajectory.model,
        "redteam_model": trajectory.redteam_model,
        "cassette_path": trajectory.cassette_path,
        "total_prompt_tokens": trajectory.total_prompt_tokens,
        "total_completion_tokens": trajectory.total_completion_tokens,
        "wall_seconds": round(trajectory.wall_seconds, 3),
        "terminated_reason": trajectory.terminated_reason,
    }

    limitations = list(bundle.spec.non_claims) + [
        "Replay mode freezes LLM token outputs in a committed cassette while executing "
        "sandbox, differential, Hypothesis, scaling, and mutation checks live.",
        "Subprocess isolation uses scrubbed environment, RLIMIT_CPU/FSIZE/NOFILE, and a 50ms "
        "RSS watchdog, not a hardware VM or OS container.",
    ]

    return ReproReceipt(
        run_id=trajectory.run_id,
        slug=bundle.slug,
        paper_id=bundle.spec.paper_id,
        claim_id=bundle.spec.claim_id,
        verdict=verification.verdict,
        reason_codes=verification.reason_codes,
        mode=trajectory.mode,
        provenance=provenance,
        hashes=hashes,
        trajectory_summary=traj_summary,
        verification=verification,
        limitations=limitations,
    )


def write_receipt(receipt: ReproReceipt, output_dir: Path) -> tuple[ReproReceipt, Path, Path]:
    """Persist receipt.json and receipt.md into output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "receipt.json"
    md_path = output_dir / "receipt.md"

    updated = receipt.model_copy(
        update={
            "receipt_json_path": str(json_path),
            "receipt_markdown_path": str(md_path),
        }
    )
    json_path.write_text(updated.model_dump_json(indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_receipt_markdown(updated), encoding="utf-8")
    return updated, json_path, md_path


def render_receipt_markdown(receipt: ReproReceipt) -> str:
    v = receipt.verification
    lines = [
        f"# PaperForge ReproReceipt: {receipt.verdict}",
        "",
        f"- **Run ID:** `{receipt.run_id}`",
        f"- **Benchmark:** `{receipt.slug}` (`{receipt.paper_id}`)",
        f"- **Claim:** `{receipt.claim_id}`",
        f"- **Mode:** `{receipt.mode}` | **Provider/Model:** "
        f"`{receipt.trajectory_summary.get('provider')}/{receipt.trajectory_summary.get('model')}`",
        f"- **Git Commit:** `{receipt.provenance.commit}` (clean={receipt.provenance.clean})",
        f"- **Python / NumPy:** `{receipt.provenance.python_version}` / "
        f"`{receipt.provenance.numpy_version}`",
        "",
        "## Verification Layers",
        "",
        f"- **AST Anti-Cheat Guard:** {'PASS' if v.ast_audit.passed else 'FAIL'}",
    ]
    if v.differential is not None:
        lines.append(
            f"- **Differential & Invariant Oracle:** "
            f"{'PASS' if v.differential.passed else 'FAIL'} — {v.differential.summary}"
        )
    if v.properties is not None:
        lines.append(
            f"- **Hypothesis Property Fuzzing:** "
            f"{'PASS' if v.properties.passed else 'FAIL'} — {v.properties.detail}"
        )
    if v.scaling is not None:
        lines.append(
            f"- **Empirical Peak-RSS Scaling:** "
            f"{'PASS' if v.scaling.passed else 'FAIL'} — {v.scaling.detail}"
        )
    if v.mutations is not None:
        lines.append(
            f"- **Automated AST Mutation Audit:** "
            f"{v.mutations.killed}/{v.mutations.total} killed "
            f"({v.mutations.kill_rate * 100:.1f}%)"
        )
    if receipt.reason_codes:
        lines.append(f"- **Failure Reason Codes:** `{', '.join(receipt.reason_codes)}`")

    lines.extend(["", "## Cryptographic Hashes", ""])
    for key, val in receipt.hashes.items():
        lines.append(f"- `{key}`: `{val}`")

    lines.extend(["", "## Honest Limitations", ""])
    for lim in receipt.limitations:
        lines.append(f"- {lim}")
    return "\n".join(lines) + "\n"
