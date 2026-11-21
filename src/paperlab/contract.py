import json
import math
import tomllib
from pathlib import Path

from .errors import PaperLabError
from .models import Comparison, RunContract


class ContractError(PaperLabError):
    """The selected paper pack does not satisfy the Gate 1 contract."""

    def __init__(self, message: str) -> None:
        super().__init__("CONTRACT_INVALID", message)


def find_project_root(start: Path | None = None) -> Path:
    candidate = (start or Path.cwd()).resolve()
    for directory in (candidate, *candidate.parents):
        if (directory / "pyproject.toml").is_file() and (directory / "papers").is_dir():
            return directory
    raise ContractError("could not find a PaperLab project root")


def load_contract(
    project_root: Path,
    slug: str,
    fixture_id: str,
    implementation_id: str = "valid",
) -> RunContract:
    pack = (project_root / "papers" / slug).resolve()
    if not pack.is_dir() or pack.parent != (project_root / "papers").resolve():
        raise ContractError(f"unknown paper pack: {slug}")

    paper = _load_toml(pack / "paper.toml")
    contract = _load_toml(pack / paper["lab"]["contract"])
    if contract.get("executor") != "python-script":
        raise ContractError("Gate 1 supports only executor='python-script'")
    if contract.get("paper_id") != paper.get("id"):
        raise ContractError("paper and reproduction contract IDs disagree")

    fixtures = {item["id"]: item for item in contract.get("fixture", [])}
    if fixture_id not in fixtures:
        raise ContractError(f"unknown fixture: {fixture_id}")

    script = _implementation_script(pack, contract, implementation_id)
    fixture = _pack_file(pack, fixtures[fixture_id]["input"])
    tolerance = _finite_nonnegative(contract.get("absolute_tolerance"), "absolute_tolerance")
    comparisons = tuple(
        Comparison(
            metric=item["metric"],
            target=_finite_number(item.get("target"), f"target for {item.get('metric')}"),
            absolute_tolerance=tolerance,
        )
        for item in contract.get("comparison", [])
        if item.get("fixture") == fixture_id
    )
    if not comparisons:
        raise ContractError(f"fixture {fixture_id} has no comparisons")
    if len({item.metric for item in comparisons}) != len(comparisons):
        raise ContractError(f"fixture {fixture_id} contains duplicate comparison metrics")

    oracle_path = _pack_file(pack, contract["oracle"])
    expected = json.loads(oracle_path.read_text())
    oracle_metrics = expected.get("fixtures", {}).get(fixture_id)
    frozen_targets = {item.metric: item.target for item in comparisons}
    if oracle_metrics != frozen_targets:
        raise ContractError("reproduction targets disagree with the independent oracle")

    return RunContract(
        paper_id=paper["id"],
        claim_id=contract["claim_id"],
        fixture_id=fixture_id,
        pack_directory=pack,
        contract_path=(pack / paper["lab"]["contract"]).resolve(),
        oracle_path=oracle_path,
        script=script,
        fixture=fixture,
        timeout_seconds=_finite_positive(contract.get("timeout_seconds"), "timeout_seconds"),
        result_name=contract["result_path"],
        comparisons=comparisons,
        implementation_id=implementation_id,
    )


def _load_toml(path: Path) -> dict:
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ContractError(f"cannot load {path}: {error}") from error


def _pack_file(pack: Path, relative: str) -> Path:
    path = (pack / relative).resolve()
    if not path.is_relative_to(pack) or not path.is_file():
        raise ContractError(f"pack file is missing or escapes the pack: {relative}")
    return path


def _implementation_script(pack: Path, contract: dict, implementation_id: str) -> Path:
    if implementation_id == "valid":
        return _pack_file(pack, contract["script"])
    mutants = contract.get("mutant", [])
    by_id = {item.get("id"): item for item in mutants}
    if len(by_id) != len(mutants):
        raise ContractError("mutant implementation IDs must be unique")
    selected = by_id.get(implementation_id)
    if selected is None:
        raise ContractError(f"unknown implementation: {implementation_id}")
    return _pack_file(pack, selected["script"])


def _finite_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise ContractError(f"{label} must be finite")
    return number


def _finite_nonnegative(value: object, label: str) -> float:
    number = _finite_number(value, label)
    if number < 0:
        raise ContractError(f"{label} must be nonnegative")
    return number


def _finite_positive(value: object, label: str) -> float:
    number = _finite_number(value, label)
    if number <= 0:
        raise ContractError(f"{label} must be positive")
    return number
