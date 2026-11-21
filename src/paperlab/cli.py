import argparse
import json
import sys

from .collector import collect_metrics
from .contract import find_project_root, load_contract
from .errors import PaperLabError
from .evaluator import evaluate
from .provenance import collect_provenance
from .receipt import write_receipts
from .runner import run_experiment


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paperlab")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run", help="run one reviewed paper-pack fixture")
    run_parser.add_argument("paper")
    run_parser.add_argument("--fixture", choices=("public", "challenge"), default="public")
    run_parser.add_argument("--implementation", default="valid")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = find_project_root()
        contract = load_contract(root, args.paper, args.fixture, args.implementation)
        provenance = collect_provenance(root)
        run = run_experiment(root, contract)
        metrics = collect_metrics(
            run.output_path,
            run.run_directory,
            run.run_id,
            {comparison.metric for comparison in contract.comparisons},
        )
        evaluation = evaluate(contract.comparisons, metrics)
        receipt, _, _ = write_receipts(contract, run, evaluation, provenance)
    except PaperLabError as error:
        print(
            json.dumps(
                {
                    "verdict": "FAIL",
                    "reason_codes": [error.reason_code],
                    "message": error.message,
                },
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2
    except OSError as error:
        print(
            json.dumps(
                {
                    "verdict": "FAIL",
                    "reason_codes": ["INTERNAL_ERROR"],
                    "message": str(error),
                },
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2

    print(json.dumps(receipt, sort_keys=True))
    return 0 if evaluation.verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
