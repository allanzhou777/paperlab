"""ImplementerAgent: bounded ReAct synthesis and sandboxed iterative repair loop."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..llm.protocol import LLMMessage, LLMProvider, ToolSpec
from ..models import AgentStep, ToolCall, ToolResult, VerificationReport
from ..provenance import sha256_text
from ..verify.benchmarks import BenchmarkBundle
from ..verify.pipeline import verify_candidate
from .state import BudgetTracker, extract_python_code, unified_code_diff

WRITE_AND_VERIFY_TOOL = ToolSpec(
    name="write_and_verify",
    description=(
        "Write candidate Python code implementing the target mechanism and execute it inside the "
        "isolated sandbox against AST guard, differential oracle, Hypothesis fuzzer, and scaling."
    ),
    parameters={
        "type": "object",
        "properties": {
            "hypothesis": {
                "type": "string",
                "description": "What bug you are fixing or what design you are testing.",
            },
            "code": {
                "type": "string",
                "description": (
                    "Complete standalone Python module implementing the required function."
                ),
            },
        },
        "required": ["hypothesis", "code"],
    },
)


def run_implementer_agent(
    bundle: BenchmarkBundle,
    spec_summary: dict[str, Any],
    provider: LLMProvider,
    budget: BudgetTracker,
    *,
    max_attempts: int = 5,
    step_index_start: int = 0,
    sandbox_root: Path | None = None,
    initial_code: str | None = None,
    repair_feedback: str | None = None,
    role_label: str = "implementer",
) -> tuple[str, VerificationReport | None, list[AgentStep]]:
    """Iteratively synthesize and repair candidate code until verified or budget-stopped."""
    edge_cases = spec_summary.get("edge_cases") or bundle.spec.invariants
    system_prompt = (
        "You are PaperForge ImplementerAgent. Your job is to write clean, numerically stable "
        "NumPy code implementing the exact paper mechanism in Python.\n"
        f"Rules:\n"
        f"- Allowed imports ONLY: {bundle.spec.allowed_imports}.\n"
        f"- Forbidden calls/modules: {bundle.spec.forbidden_calls}.\n"
        f"- Required top-level function signature: `{bundle.spec.signature_hint}`\n"
        "- Always submit complete, self-contained module source via `write_and_verify`.\n"
        "- Read every sandbox/oracle diagnostic carefully and fix root causes."
    )

    if repair_feedback and initial_code:
        user_prompt = (
            f"Red-Team adversarial testing broke your implementation!\n"
            f"Counterexample / Failure:\n{repair_feedback}\n\n"
            f"Previous code:\n```python\n{initial_code}\n```\n\n"
            "Fix the root cause and submit the patched module via `write_and_verify`."
        )
    else:
        user_prompt = (
            f"Target mechanism: {bundle.spec.paper_title}\n"
            f"Signature: `{bundle.spec.signature_hint}`\n"
            f"Spec checklist:\n"
            + "\n".join(f"- {item}" for item in edge_cases)
            + f"\n\n--- PAPER EXCERPT ---\n{bundle.paper_excerpt}\n\n"
            "Write the full implementation and call `write_and_verify`."
        )

    messages: list[LLMMessage] = [
        LLMMessage(role="system", content=system_prompt),
        LLMMessage(role="user", content=user_prompt),
    ]

    steps: list[AgentStep] = []
    prev_code: str | None = initial_code
    best_code = initial_code or ""
    last_report: VerificationReport | None = None

    for attempt in range(max_attempts):
        budget.check_before_step(role_label)
        response = provider.chat(messages, [WRITE_AND_VERIFY_TOOL], role=role_label)
        budget.record_turn(response.prompt_tokens, response.completion_tokens)

        tool_calls = list(response.tool_calls)
        code: str | None = None
        tc_used: ToolCall | None = None

        for tc in tool_calls:
            if tc.name == "write_and_verify" and isinstance(tc.arguments.get("code"), str):
                code = tc.arguments["code"]
                tc_used = tc
                break

        if code is None:
            extracted = extract_python_code(response.content)
            if extracted is not None:
                code = extracted
                tc_used = ToolCall(
                    id=f"imp_extract_{attempt}",
                    name="write_and_verify",
                    arguments={"hypothesis": "Extracted from assistant code block", "code": code},
                )
                tool_calls = [tc_used]

        if code is None or tc_used is None:
            err_msg = (
                "No Python code or `write_and_verify` tool call detected. "
                "Please invoke `write_and_verify(hypothesis, code)`."
            )
            tr = ToolResult(
                tool_call_id="missing_call",
                name="write_and_verify",
                ok=False,
                output={"error": err_msg},
            )
            steps.append(
                AgentStep(
                    step_index=step_index_start + len(steps),
                    agent_role=role_label,  # type: ignore[arg-type]
                    model=response.model or provider.model_name,
                    latency_ms=response.latency_ms,
                    prompt_tokens=response.prompt_tokens,
                    completion_tokens=response.completion_tokens,
                    assistant_content=response.content,
                    reasoning_content=response.reasoning_content,
                    tool_calls=tool_calls,
                    tool_results=[tr],
                )
            )
            messages.append(LLMMessage(role="assistant", content=response.content))
            messages.append(LLMMessage(role="user", content=err_msg))
            continue

        report = verify_candidate(
            bundle,
            code,
            sandbox_root=sandbox_root,
            run_properties=True,
            run_scaling=True,
            run_mutations=False,
        )
        last_report = report
        best_code = code
        diff_text = unified_code_diff(prev_code, code)
        prev_code = code

        feedback_payload = _format_verification_feedback(report)
        llm_feedback_payload = _format_verification_feedback(report, deterministic_for_llm=True)
        tr = ToolResult(
            tool_call_id=tc_used.id,
            name="write_and_verify",
            ok=(report.verdict == "PASS"),
            output=feedback_payload,
        )

        steps.append(
            AgentStep(
                step_index=step_index_start + len(steps),
                agent_role=role_label,  # type: ignore[arg-type]
                model=response.model or provider.model_name,
                latency_ms=response.latency_ms,
                prompt_tokens=response.prompt_tokens,
                completion_tokens=response.completion_tokens,
                assistant_content=response.content,
                reasoning_content=response.reasoning_content,
                tool_calls=[tc_used],
                tool_results=[tr],
                candidate_sha256=sha256_text(code),
                diff_from_previous=diff_text or None,
            )
        )

        if report.verdict == "PASS":
            return best_code, report, steps

        messages.append(
            LLMMessage(
                role="assistant",
                content=response.content,
                tool_calls=[tc_used],
            )
        )
        messages.append(
            LLMMessage(
                role="tool",
                tool_call_id=tc_used.id,
                name="write_and_verify",
                content=json.dumps(llm_feedback_payload, indent=2, sort_keys=True),
            )
        )

    return best_code, last_report, steps


SANDBOX_PATH_RE = re.compile(r"(?:[^\s'\"]*/)?\.paperforge/sandbox/run_[0-9a-f]+/")
TMP_SANDBOX_RE = re.compile(r"(?:[^\s'\"]*/)?paperforge_[0-9a-f]+_[^/\s'\"]+/")


def _sanitize_for_llm(text: str) -> str:
    cleaned = SANDBOX_PATH_RE.sub("/sandbox/", text)
    return TMP_SANDBOX_RE.sub("/sandbox/", cleaned)


def _format_verification_feedback(
    report: VerificationReport, *, deterministic_for_llm: bool = False
) -> dict[str, Any]:
    """Return actionable diagnostics to the Implementer without leaking oracle code."""
    feedback: dict[str, Any] = {
        "verdict": report.verdict,
        "reason_codes": report.reason_codes,
    }
    if not report.ast_audit.passed:
        feedback["ast_violations"] = [v.model_dump() for v in report.ast_audit.violations]
        return feedback
    if report.ast_audit.warnings:
        feedback["ast_warnings"] = report.ast_audit.warnings
    if report.differential is not None:
        failing_cases = []
        for c in report.differential.cases:
            if not c.passed:
                cd = c.model_dump()
                if deterministic_for_llm:
                    cd.pop("max_abs_err", None)
                    cd.pop("max_rel_err", None)
                    cd["detail"] = _sanitize_for_llm(cd.get("detail", ""))
                failing_cases.append(cd)
        summary = (
            _sanitize_for_llm(report.differential.summary)
            if deterministic_for_llm
            else report.differential.summary
        )
        feedback["differential"] = {
            "passed": report.differential.passed,
            "summary": summary,
            "failing_cases": failing_cases[:3],
        }
    if report.properties is not None:
        prop_dict = report.properties.model_dump()
        if deterministic_for_llm:
            prop_dict.pop("max_abs_err", None)
            prop_dict["detail"] = _sanitize_for_llm(prop_dict.get("detail", ""))
        feedback["properties"] = prop_dict
    if report.scaling is not None:
        if deterministic_for_llm:
            feedback["scaling"] = {
                "passed": report.scaling.passed,
                "reason_code": report.scaling.reason_code,
                "max_allowed_exponent": report.scaling.max_allowed_exponent,
                "max_allowed_delta_mb": report.scaling.max_allowed_delta_mb,
                "summary": (
                    "Sub-quadratic O(N) peak RSS scaling verified."
                    if report.scaling.passed
                    else "SCALING_VIOLATION: Peak RSS scales quadratically O(N^2) or exceeds "
                    f"{report.scaling.max_allowed_delta_mb} MB. Use tiled online softmax without "
                    "materializing an N x N matrix."
                ),
            }
        else:
            feedback["scaling"] = {
                "passed": report.scaling.passed,
                "candidate_exponent": report.scaling.candidate_exponent,
                "max_allowed_exponent": report.scaling.max_allowed_exponent,
                "candidate_max_delta_mb": report.scaling.candidate_max_delta_mb,
                "max_allowed_delta_mb": report.scaling.max_allowed_delta_mb,
                "detail": report.scaling.detail,
            }
    return feedback
