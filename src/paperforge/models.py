"""Pydantic v2 domain models for PaperForge specs, sandbox, verification, and agents."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ScalingContract(BaseModel):
    """Empirical memory-scaling contract for algorithms claiming sub-quadratic memory."""

    ns: list[int]
    d: int = 32
    batch_size: int = 1
    block_size: int = 64
    max_scaling_exponent: float = 1.45
    max_peak_delta_mb_at_max_n: float = 35.0


class MechanismSpec(BaseModel):
    """Formal specification for a target paper mechanism benchmark."""

    schema_version: int = 1
    slug: str
    paper_id: str
    paper_title: str
    claim_id: str
    required_function: str
    signature_hint: str
    atol: float = 1e-5
    rtol: float = 1e-4
    allowed_imports: list[str] = Field(default_factory=lambda: ["numpy", "math", "typing"])
    forbidden_calls: list[str] = Field(default_factory=list)
    forbid_full_attention_matrix: bool = False
    scaling: ScalingContract | None = None
    invariants: list[str] = Field(default_factory=list)
    non_claims: list[str] = Field(default_factory=list)


class AstViolation(BaseModel):
    """A single static policy or anti-reward-hacking violation."""

    code: str
    message: str
    line: int | None = None
    col: int | None = None


class AstAuditResult(BaseModel):
    """Output of static AST security and anti-cheat inspection."""

    passed: bool
    violations: list[AstViolation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    defined_functions: list[str] = Field(default_factory=list)
    imports: list[str] = Field(default_factory=list)


class SandboxResult(BaseModel):
    """Result of executing untrusted code inside the isolated subprocess sandbox."""

    run_id: str
    status: Literal[
        "OK",
        "SANDBOX_TIMEOUT",
        "SANDBOX_OOM",
        "COMMAND_FAILED",
        "RESULT_MISSING",
        "RESULT_ESCAPE",
        "RESULT_INVALID",
        "NON_FINITE_OUTPUT",
    ]
    exit_code: int | None = None
    duration_seconds: float
    peak_rss_mb: float = 0.0
    stdout: str = ""
    stderr: str = ""
    payload: dict[str, Any] | None = None
    error_message: str | None = None


class DifferentialCaseResult(BaseModel):
    """Outcome of a single deterministic or invariant differential check."""

    case_id: str
    passed: bool
    max_abs_err: float | None = None
    max_rel_err: float | None = None
    reason_code: str | None = None
    detail: str = ""


class DifferentialResult(BaseModel):
    """Aggregate result of differential reference and invariant checks."""

    passed: bool
    cases: list[DifferentialCaseResult] = Field(default_factory=list)
    reason_code: str | None = None
    summary: str = ""


class PropertyResult(BaseModel):
    """Outcome of Hypothesis property-based fuzzing against the independent oracle."""

    passed: bool
    num_examples_tested: int = 0
    counterexample: dict[str, Any] | None = None
    max_abs_err: float | None = None
    reason_code: str | None = None
    detail: str = ""


class ScalingMeasurement(BaseModel):
    """Single subprocess peak-RSS measurement at input size N."""

    n: int
    delta_mb: float
    peak_rss_mb: float
    baseline_rss_mb: float
    duration_seconds: float


class ScalingResult(BaseModel):
    """Empirical memory-scaling analysis comparing candidate against reference baseline."""

    passed: bool
    candidate_exponent: float | None = None
    max_allowed_exponent: float
    candidate_max_delta_mb: float | None = None
    max_allowed_delta_mb: float
    measurements: list[ScalingMeasurement] = Field(default_factory=list)
    naive_exponent: float | None = None
    naive_measurements: list[ScalingMeasurement] = Field(default_factory=list)
    reason_code: str | None = None
    detail: str = ""


class MutantResult(BaseModel):
    """Execution outcome of a single AST-mutated candidate variant."""

    mutant_id: str
    operator: str
    line: int | None = None
    description: str
    killed: bool
    discriminator_layer: str | None = None
    reason_code: str | None = None


class MutationAuditResult(BaseModel):
    """Automated AST mutation testing summary."""

    total: int
    killed: int
    survived: int
    kill_rate: float
    mutants: list[MutantResult] = Field(default_factory=list)


class VerificationReport(BaseModel):
    """Unified 4-layer verification verdict for a candidate implementation."""

    slug: str
    verdict: Literal["PASS", "FAIL"]
    reason_codes: list[str] = Field(default_factory=list)
    code_sha256: str
    ast_audit: AstAuditResult
    differential: DifferentialResult | None = None
    properties: PropertyResult | None = None
    scaling: ScalingResult | None = None
    mutations: MutationAuditResult | None = None


class ToolCall(BaseModel):
    """Structured tool invocation requested by an agent."""

    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    """Result returned by a tool to the agent."""

    tool_call_id: str
    name: str
    ok: bool
    output: dict[str, Any] = Field(default_factory=dict)


class AgentStep(BaseModel):
    """A single recorded turn in a multi-agent trajectory."""

    step_index: int
    agent_role: Literal["spec", "human_gate", "implementer", "redteam", "repair"]
    model: str
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    assistant_content: str = ""
    reasoning_content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_results: list[ToolResult] = Field(default_factory=list)
    candidate_sha256: str | None = None
    diff_from_previous: str | None = None


class BudgetConfig(BaseModel):
    """Hard resource limits for an agent run."""

    max_steps: int = 12
    max_tokens: int = 120_000
    max_wall_seconds: float = 480.0


class AgentTrajectory(BaseModel):
    """Complete multi-agent execution record across Spec, Implementer, and RedTeam."""

    run_id: str
    slug: str
    mode: Literal["live", "replay"]
    provider: str
    model: str
    redteam_model: str
    cassette_path: str | None = None
    human_approved: bool = True
    extracted_spec_summary: dict[str, Any] = Field(default_factory=dict)
    redteam_findings: dict[str, Any] = Field(default_factory=dict)
    steps: list[AgentStep] = Field(default_factory=list)
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    wall_seconds: float = 0.0
    terminated_reason: str = "COMPLETED"
    final_code: str = ""


class Provenance(BaseModel):
    """Git and runtime provenance bound to every verification receipt."""

    commit: str
    clean: bool
    python_version: str
    numpy_version: str
    platform: str
    recorded_at: str


class ReproReceipt(BaseModel):
    """Auditable final evidence package linking trajectory, hashes, and verification layers."""

    schema_version: int = 1
    run_id: str
    slug: str
    paper_id: str
    claim_id: str
    verdict: Literal["PASS", "FAIL"]
    reason_codes: list[str] = Field(default_factory=list)
    mode: Literal["live", "replay"]
    provenance: Provenance
    hashes: dict[str, str] = Field(default_factory=dict)
    trajectory_summary: dict[str, Any] = Field(default_factory=dict)
    verification: VerificationReport
    limitations: list[str] = Field(default_factory=list)
    receipt_json_path: str | None = None
    receipt_markdown_path: str | None = None
