import argparse
import json
import sys
from pathlib import Path

from .contract import find_project_root
from .errors import PaperLabError
from .study import run_demo, run_study, study_status
from .web import serve
from .workflow import execute_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paperlab")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run", help="run one reviewed paper-pack fixture")
    run_parser.add_argument("paper")
    run_parser.add_argument("--fixture", choices=("public", "challenge"), default="public")
    run_parser.add_argument("--implementation", default="valid")
    study_parser = subparsers.add_parser("study", help="run or resume a reviewed study session")
    study_parser.add_argument("paper")
    study_parser.add_argument("--resume")
    study_parser.add_argument("--replay", type=Path)
    study_parser.add_argument("--export", type=Path)
    study_parser.add_argument("--review-due", action="store_true")
    status_parser = subparsers.add_parser("status", help="show study and review state")
    status_parser.add_argument("paper")
    demo_parser = subparsers.add_parser("demo", help="replay the reviewed defense workflow")
    demo_parser.add_argument("paper")
    serve_parser = subparsers.add_parser("serve", help="serve the plain local web interface")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8000)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        root = find_project_root()
        if args.command == "run":
            receipt = execute_run(root, args.paper, args.fixture, args.implementation)
            print(json.dumps(receipt, sort_keys=True))
            return 0 if receipt["verdict"] == "PASS" else 1
        if args.command == "study":
            if args.resume and args.review_due:
                raise PaperLabError(
                    "CONTRACT_INVALID", "--resume and --review-due cannot be combined"
                )
            return run_study(
                root,
                args.paper,
                resume_id=args.resume,
                replay_path=args.replay,
                export_path=args.export,
                review_due=args.review_due,
            )
        if args.command == "demo":
            return run_demo(root, args.paper)
        if args.command == "serve":
            serve(root, args.host, args.port)
            return 0
        print(json.dumps(study_status(root, args.paper), indent=2, sort_keys=True))
        return 0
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

    raise AssertionError("unreachable command")


if __name__ == "__main__":
    raise SystemExit(main())
