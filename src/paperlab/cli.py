import argparse
import json
import sys

from .contract import ContractError, find_project_root, load_contract
from .evaluator import evaluate
from .receipt import write_receipts
from .runner import RunError, run_experiment


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paperlab")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run", help="run one reviewed paper-pack fixture")
    run_parser.add_argument("paper")
    run_parser.add_argument("--fixture", choices=("public", "challenge"), default="public")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = find_project_root()
        contract = load_contract(root, args.paper, args.fixture)
        run, metrics = run_experiment(root, contract)
        evaluation = evaluate(contract.comparisons, metrics)
        receipt, _, _ = write_receipts(contract, run, evaluation)
    except (ContractError, RunError, OSError) as error:
        print(f"paperlab: {error}", file=sys.stderr)
        return 2

    print(json.dumps(receipt, sort_keys=True))
    return 0 if evaluation.verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
