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
    script: Path
    fixture: Path
    timeout_seconds: float
    result_name: str
    comparisons: tuple[Comparison, ...]


@dataclass(frozen=True)
class RunResult:
    run_id: str
    run_directory: Path
    output_path: Path
    return_code: int
    stdout: str
    stderr: str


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
