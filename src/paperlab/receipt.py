import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from .models import Evaluation, Provenance, RunContract, RunResult


def write_receipts(
    contract: RunContract,
    run: RunResult,
    evaluation: Evaluation,
    provenance: Provenance,
) -> tuple[dict, Path, Path]:
    json_path = run.run_directory / "receipt.json"
    markdown_path = run.run_directory / "receipt.md"
    payload = {
        "schema_version": 1,
        "paper_id": contract.paper_id,
        "claim_id": contract.claim_id,
        "fixture_id": contract.fixture_id,
        "implementation_id": contract.implementation_id,
        "run_id": run.run_id,
        "verdict": evaluation.verdict,
        "reason_codes": [] if evaluation.verdict == "PASS" else ["METRIC_MISMATCH"],
        "provenance": asdict(provenance),
        "execution": {
            "argv": list(run.argv),
            "pack_directory": str(contract.pack_directory),
            "run_directory": str(run.run_directory),
            "started_at": run.started_at,
            "ended_at": run.ended_at,
            "duration_seconds": run.duration_seconds,
            "return_code": run.return_code,
        },
        "hashes": {
            "contract_sha256": _sha256_file(contract.contract_path),
            "oracle_sha256": _sha256_file(contract.oracle_path),
            "fixture_sha256": _sha256_file(contract.fixture),
            "script_sha256": _sha256_file(contract.script),
            "result_sha256": _sha256_file(run.output_path),
            "stdout_sha256": _sha256_file(run.stdout_path),
            "stderr_sha256": _sha256_file(run.stderr_path),
        },
        "metrics": [asdict(decision) for decision in evaluation.decisions],
        "limitations": [
            "Execution uses trusted local Python and is not isolated by an OS sandbox.",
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
        f"- Implementation: `{payload['implementation_id']}`",
        f"- Run: `{payload['run_id']}`",
        f"- Commit: `{payload['provenance']['commit']}`",
        f"- Clean tree: `{payload['provenance']['clean']}`",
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


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65_536), b""):
            digest.update(chunk)
    return digest.hexdigest()
