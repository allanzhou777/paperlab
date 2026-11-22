from pathlib import Path

from .collector import collect_metrics
from .contract import load_contract
from .evaluator import evaluate
from .provenance import collect_provenance
from .receipt import write_receipts
from .runner import run_experiment


def execute_run(
    project_root: Path,
    slug: str,
    fixture_id: str = "public",
    implementation_id: str = "valid",
) -> dict:
    contract = load_contract(project_root, slug, fixture_id, implementation_id)
    provenance = collect_provenance(project_root)
    run = run_experiment(project_root, contract)
    metrics = collect_metrics(
        run.output_path,
        run.run_directory,
        run.run_id,
        {comparison.metric for comparison in contract.comparisons},
    )
    evaluation = evaluate(contract.comparisons, metrics)
    receipt, _, _ = write_receipts(contract, run, evaluation, provenance)
    return receipt
