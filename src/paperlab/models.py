from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Comparison:
    metric: str
    target: float
    absolute_tolerance: float


@dataclass(frozen=True)
class RunContract:
    paper_id: str
    claim_id: str
    fixture_id: str
    pack_directory: Path
    contract_path: Path
    oracle_path: Path
    script: Path
    fixture: Path
    timeout_seconds: float
    result_name: str
    comparisons: tuple[Comparison, ...]
    implementation_id: str = "valid"


@dataclass(frozen=True)
class RunResult:
    run_id: str
    run_directory: Path
    output_path: Path
    return_code: int
    argv: tuple[str, ...]
    started_at: str
    ended_at: str
    duration_seconds: float
    stdout_path: Path
    stderr_path: Path


@dataclass(frozen=True)
class Provenance:
    commit: str
    clean: bool
    python_version: str
    platform: str


@dataclass(frozen=True)
class MetricDecision:
    metric: str
    target: float
    observed: float | None
    absolute_tolerance: float
    absolute_error: float | None
    passed: bool


@dataclass(frozen=True)
class Evaluation:
    verdict: str
    decisions: tuple[MetricDecision, ...]
