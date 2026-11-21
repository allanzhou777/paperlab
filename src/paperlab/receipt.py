import json
from dataclasses import asdict
from pathlib import Path

from .models import Evaluation, RunContract, RunResult


def write_receipts(
    contract: RunContract, run: RunResult, evaluation: Evaluation
) -> tuple[dict, Path, Path]:
    json_path = run.run_directory / "receipt.json"
    markdown_path = run.run_directory / "receipt.md"
    payload = {
        "schema_version": 1,
        "paper_id": contract.paper_id,
        "claim_id": contract.claim_id,
        "fixture_id": contract.fixture_id,
        "run_id": run.run_id,
        "verdict": evaluation.verdict,
        "metrics": [asdict(decision) for decision in evaluation.decisions],
        "limitations": [
            "Gate 1 does not yet enforce clean Git state or hardened freshness checks.",
            "This verifies one tiny mechanism, not the paper's headline empirical results.",
        ],
        "receipt_json": str(json_path),
        "receipt_markdown": str(markdown_path),
    }
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    markdown_path.write_text(_render_markdown(payload))
    return payload, json_path, markdown_path


def _render_markdown(payload: dict) -> str:
    lines = [
        f"# PaperLab receipt: {payload['verdict']}",
        "",
        f"- Paper: `{payload['paper_id']}`",
        f"- Claim: `{payload['claim_id']}`",
        f"- Fixture: `{payload['fixture_id']}`",
        f"- Run: `{payload['run_id']}`",
        "",
        "## Comparisons",
        "",
        "| Metric | Target | Observed | Tolerance | Result |",
        "|---|---:|---:|---:|---|",
    ]
    for metric in payload["metrics"]:
        result = "PASS" if metric["passed"] else "FAIL"
        lines.append(
            f"| `{metric['metric']}` | {metric['target']} | {metric['observed']} | "
            f"{metric['absolute_tolerance']} | {result} |"
        )
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {limitation}" for limitation in payload["limitations"])
    return "\n".join(lines) + "\n"
