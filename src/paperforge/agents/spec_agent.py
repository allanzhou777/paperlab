"""SpecAgent: extracts formal mechanism contract & edge-case checklist from paper excerpt."""

from __future__ import annotations

from typing import Any

from ..llm.protocol import LLMMessage, LLMProvider, ToolSpec
from ..models import AgentStep, ToolCall, ToolResult
from ..verify.benchmarks import BenchmarkBundle
from .state import BudgetTracker

SPEC_TOOL = ToolSpec(
    name="submit_mechanism_spec",
    description="Submit the extracted formal contract, key equations, and edge-case checklist.",
    parameters={
        "type": "object",
        "properties": {
            "summary": {"type": "string", "description": "Concise summary of the mechanism."},
            "key_equations": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Core equations or algorithmic recurrences.",
            },
            "edge_cases": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Critical numerical, shape, or memory edge cases to verify.",
            },
            "complexity_claim": {
                "type": "string",
                "description": "Declared memory or compute complexity invariant.",
            },
        },
        "required": ["summary", "key_equations", "edge_cases", "complexity_claim"],
    },
)


def run_spec_agent(
    bundle: BenchmarkBundle,
    provider: LLMProvider,
    budget: BudgetTracker,
    *,
    step_index_start: int = 0,
) -> tuple[dict[str, Any], list[AgentStep]]:
    """Run SpecAgent to extract a structured implementation checklist from the paper excerpt."""
    budget.check_before_step("spec")
    system_prompt = (
        "You are PaperForge SpecAgent. Read the provided research paper excerpt and target "
        "mechanism contract, then call `submit_mechanism_spec` with the exact equations, "
        "complexity constraints, and subtle failure edge cases an implementer must handle."
    )
    user_prompt = (
        f"Benchmark: {bundle.slug} ({bundle.spec.paper_title})\n"
        f"Required signature: `{bundle.spec.signature_hint}`\n"
        f"Allowed imports: {bundle.spec.allowed_imports}\n"
        f"Declared invariants:\n"
        + "\n".join(f"- {inv}" for inv in bundle.spec.invariants)
        + f"\n\n--- PAPER EXCERPT ---\n{bundle.paper_excerpt}"
    )

    messages = [
        LLMMessage(role="system", content=system_prompt),
        LLMMessage(role="user", content=user_prompt),
    ]
    response = provider.chat(messages, [SPEC_TOOL], role="spec")
    budget.record_turn(response.prompt_tokens, response.completion_tokens)

    extracted: dict[str, Any] = {}
    tool_calls = list(response.tool_calls)
    tool_results: list[ToolResult] = []

    if tool_calls:
        tc = tool_calls[0]
        extracted = dict(tc.arguments)
        tool_results.append(
            ToolResult(
                tool_call_id=tc.id,
                name=tc.name,
                ok=True,
                output={"accepted": True, "edge_cases_count": len(extracted.get("edge_cases", []))},
            )
        )
    else:
        extracted = {
            "summary": response.content.strip()[:500] or bundle.spec.paper_title,
            "key_equations": [],
            "edge_cases": list(bundle.spec.invariants),
            "complexity_claim": bundle.spec.claim_id,
        }
        tc = ToolCall(id="spec_implicit", name="submit_mechanism_spec", arguments=extracted)
        tool_calls = [tc]
        tool_results.append(
            ToolResult(
                tool_call_id=tc.id,
                name=tc.name,
                ok=True,
                output={"accepted": True, "fallback_from_text": True},
            )
        )

    step = AgentStep(
        step_index=step_index_start,
        agent_role="spec",
        model=response.model or provider.model_name,
        latency_ms=response.latency_ms,
        prompt_tokens=response.prompt_tokens,
        completion_tokens=response.completion_tokens,
        assistant_content=response.content,
        reasoning_content=response.reasoning_content,
        tool_calls=tool_calls,
        tool_results=tool_results,
    )
    return extracted, [step]
