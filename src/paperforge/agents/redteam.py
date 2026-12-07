"""RedTeamAgent: independent adversarial tester with isolated context and live probes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..errors import PaperForgeError
from ..llm.protocol import LLMMessage, LLMProvider, ToolSpec
from ..models import AgentStep, ToolResult
from ..verify.benchmarks import BenchmarkBundle
from ..verify.differential import run_single_probe
from ..verify.mutator import run_mutation_audit
from ..verify.probes import build_probe_case
from .implementer import _sanitize_for_llm
from .state import BudgetTracker

REDTEAM_TOOLS = [
    ToolSpec(
        name="probe_adversarial_case",
        description=(
            "Run the candidate implementation against the independent oracle on a parameterized "
            "extreme/edge-case input inside the sandbox."
        ),
        parameters={
            "type": "object",
            "properties": {
                "rationale": {
                    "type": "string",
                    "description": "Why this edge case might break the candidate.",
                },
                "params": {
                    "type": "object",
                    "description": (
                        "Benchmark parameters. For flash-attention: {n, d, dv, block_size, causal, "
                        "logit_scale, seed}. For rope: {n, d, base, max_pos, seed}. For lora: "
                        "{n, d_in, d_out, r, alpha, zero_b, seed}."
                    ),
                },
            },
            "required": ["rationale", "params"],
        },
    ),
    ToolSpec(
        name="run_ast_mutation_audit",
        description="Run automated AST semantic mutation testing to measure oracle kill rate.",
        parameters={"type": "object", "properties": {}},
    ),
    ToolSpec(
        name="submit_redteam_report",
        description="Conclude the adversarial audit with PASS or BREAK and findings.",
        parameters={
            "type": "object",
            "properties": {
                "verdict": {"type": "string", "enum": ["PASS", "BREAK"]},
                "summary": {"type": "string"},
                "findings": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["verdict", "summary", "findings"],
        },
    ),
]


def run_redteam_agent(
    bundle: BenchmarkBundle,
    candidate_code: str,
    provider: LLMProvider,
    budget: BudgetTracker,
    *,
    max_turns: int = 4,
    step_index_start: int = 0,
    sandbox_root: Path | None = None,
) -> tuple[dict[str, Any], list[AgentStep]]:
    """Run an independent Red-Team agent to hunt edge-case bugs & check AST mutations."""
    system_prompt = (
        "You are PaperForge RedTeamAgent — an independent adversarial verifier.\n"
        "You have NEVER seen the implementer's reasoning. Inspect the candidate code carefully "
        "for edge-case bugs (N=1, non-divisible block sizes, extreme logits causing overflow/NaN, "
        "causal boundary off-by-one, wrong dimensions, missing scaling). Use "
        "`probe_adversarial_case` to test concrete edge inputs, `run_ast_mutation_audit` to check "
        "mutation kill score, and finally call `submit_redteam_report`."
    )
    user_prompt = (
        f"Benchmark: {bundle.slug} ({bundle.spec.paper_title})\n"
        f"Contract invariants:\n"
        + "\n".join(f"- {inv}" for inv in bundle.spec.invariants)
        + f"\n\n--- CANDIDATE CODE ---\n```python\n{candidate_code}\n```\n\n"
        "Run at least one targeted adversarial probe and AST mutation audit, then submit report."
    )

    messages: list[LLMMessage] = [
        LLMMessage(role="system", content=system_prompt),
        LLMMessage(role="user", content=user_prompt),
    ]

    steps: list[AgentStep] = []
    discovered_failure: dict[str, Any] | None = None
    mutation_summary: dict[str, Any] | None = None
    final_report: dict[str, Any] | None = None

    for _ in range(max_turns):
        budget.check_before_step("redteam")
        response = provider.chat(messages, REDTEAM_TOOLS, role="redteam")
        budget.record_turn(response.prompt_tokens, response.completion_tokens)

        tool_results: list[ToolResult] = []
        submitted = False

        if not response.tool_calls:
            steps.append(
                AgentStep(
                    step_index=step_index_start + len(steps),
                    agent_role="redteam",
                    model=response.model or provider.model_name,
                    latency_ms=response.latency_ms,
                    prompt_tokens=response.prompt_tokens,
                    completion_tokens=response.completion_tokens,
                    assistant_content=response.content,
                    reasoning_content=response.reasoning_content,
                )
            )
            messages.append(LLMMessage(role="assistant", content=response.content))
            messages.append(
                LLMMessage(
                    role="user",
                    content=(
                        "Please call `probe_adversarial_case`, `run_ast_mutation_audit`, "
                        "or `submit_redteam_report`."
                    ),
                )
            )
            continue

        for tc in response.tool_calls:
            if tc.name == "probe_adversarial_case":
                params = dict(tc.arguments.get("params") or {})
                rationale = str(tc.arguments.get("rationale") or "")
                try:
                    case = build_probe_case(bundle.slug, params)
                    probe_res = run_single_probe(
                        bundle, candidate_code, case, sandbox_root=sandbox_root
                    )
                    out_dict = probe_res.model_dump()
                    out_dict["rationale"] = rationale
                    out_dict["params"] = params
                    if not probe_res.passed and discovered_failure is None:
                        discovered_failure = {
                            "rationale": rationale,
                            "params": params,
                            "detail": probe_res.detail,
                            "reason_code": probe_res.reason_code,
                        }
                    tool_results.append(
                        ToolResult(tool_call_id=tc.id, name=tc.name, ok=True, output=out_dict)
                    )
                except PaperForgeError as exc:
                    tool_results.append(
                        ToolResult(
                            tool_call_id=tc.id,
                            name=tc.name,
                            ok=False,
                            output=exc.to_dict(),
                        )
                    )
            elif tc.name == "run_ast_mutation_audit":
                audit = run_mutation_audit(bundle, candidate_code, sandbox_root=sandbox_root)
                mutation_summary = audit.model_dump()
                tool_results.append(
                    ToolResult(
                        tool_call_id=tc.id,
                        name=tc.name,
                        ok=True,
                        output={
                            "total": audit.total,
                            "killed": audit.killed,
                            "survived": audit.survived,
                            "kill_rate": audit.kill_rate,
                        },
                    )
                )
            elif tc.name == "submit_redteam_report":
                final_report = dict(tc.arguments)
                submitted = True
                tool_results.append(
                    ToolResult(
                        tool_call_id=tc.id,
                        name=tc.name,
                        ok=True,
                        output={"recorded": True},
                    )
                )
            else:
                tool_results.append(
                    ToolResult(
                        tool_call_id=tc.id,
                        name=tc.name,
                        ok=False,
                        output={"error": f"Unknown tool '{tc.name}'"},
                    )
                )

        steps.append(
            AgentStep(
                step_index=step_index_start + len(steps),
                agent_role="redteam",
                model=response.model or provider.model_name,
                latency_ms=response.latency_ms,
                prompt_tokens=response.prompt_tokens,
                completion_tokens=response.completion_tokens,
                assistant_content=response.content,
                reasoning_content=response.reasoning_content,
                tool_calls=list(response.tool_calls),
                tool_results=tool_results,
            )
        )

        if submitted:
            break

        messages.append(
            LLMMessage(
                role="assistant",
                content=response.content,
                tool_calls=list(response.tool_calls),
            )
        )
        for tr in tool_results:
            llm_out = dict(tr.output)
            llm_out.pop("max_abs_err", None)
            llm_out.pop("max_rel_err", None)
            if isinstance(llm_out.get("detail"), str):
                llm_out["detail"] = _sanitize_for_llm(llm_out["detail"])
            messages.append(
                LLMMessage(
                    role="tool",
                    tool_call_id=tr.tool_call_id,
                    name=tr.name,
                    content=json.dumps(llm_out, indent=2, sort_keys=True),
                )
            )

    if final_report is None:
        final_report = {
            "verdict": "BREAK" if discovered_failure else "PASS",
            "summary": (
                f"Discovered adversarial failure: {discovered_failure['detail']}"
                if discovered_failure
                else "No counterexample broke the candidate within Red-Team budget."
            ),
            "findings": [discovered_failure["detail"]] if discovered_failure else [],
        }

    # Authoritative override: if any live probe actually failed, verdict MUST be BREAK
    if discovered_failure is not None:
        final_report["verdict"] = "BREAK"
        final_report["counterexample"] = discovered_failure
    if mutation_summary is not None:
        final_report["mutation_audit"] = mutation_summary

    return final_report, steps
