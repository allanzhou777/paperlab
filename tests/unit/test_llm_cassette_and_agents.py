"""Unit tests for LLM cassette VCR, budget enforcement, multi-turn repair, and Red-Team loop."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from paperforge.agents.orchestrator import run_paperforge_pipeline
from paperforge.errors import PaperForgeError
from paperforge.llm.cassette import CassetteSession, ReplayLLMProvider
from paperforge.llm.protocol import LLMMessage, LLMResponse, ToolSpec
from paperforge.models import BudgetConfig, ToolCall

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ScriptedLLMProvider:
    """Deterministic scripted provider for unit testing multi-agent loops."""

    def __init__(self, model: str, responses: list[LLMResponse]) -> None:
        self._model = model
        self._responses = list(responses)
        self._idx = 0

    @property
    def provider_name(self) -> str:
        return "scripted"

    @property
    def model_name(self) -> str:
        return self._model

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[ToolSpec] | None = None,
        *,
        role: str = "agent",
    ) -> LLMResponse:
        del messages, tools, role
        resp = self._responses[self._idx]
        self._idx += 1
        return resp


VALID_FLASH_CODE = """
from __future__ import annotations
import math
import numpy as np

def flash_attention(
    q: np.ndarray,
    k: np.ndarray,
    v: np.ndarray,
    *,
    causal: bool = False,
    block_size: int = 32,
) -> np.ndarray:
    n, d = q.shape
    dv = v.shape[1]
    out = np.zeros((n, dv), dtype=np.float64)
    scale = 1.0 / math.sqrt(d)
    for i in range(0, n, block_size):
        qi = q[i : i + block_size]
        bi = qi.shape[0]
        m_i = np.full((bi, 1), -np.inf, dtype=np.float64)
        l_i = np.zeros((bi, 1), dtype=np.float64)
        acc = np.zeros((bi, dv), dtype=np.float64)
        j_end = min(n, i + bi) if causal else n
        for j in range(0, j_end, block_size):
            kj = k[j : j + block_size]
            vj = v[j : j + block_size]
            s = (qi @ kj.T) * scale
            if causal:
                r_idx = np.arange(i, i + bi)[:, None]
                c_idx = np.arange(j, j + kj.shape[0])[None, :]
                s = np.where(r_idx < c_idx, -np.inf, s)
            valid = np.any(np.isfinite(s), axis=-1, keepdims=True)
            s_safe = np.where(valid, s, 0.0)
            m_ij = np.max(s_safe, axis=-1, keepdims=True)
            m_new = np.where(valid, np.maximum(m_i, m_ij), m_i)
            alpha = np.where(np.isfinite(m_i) & valid, np.exp(m_i - m_new), 1.0)
            p = np.where(valid & np.isfinite(s), np.exp(s - m_new), 0.0)
            l_new = alpha * l_i + np.sum(p, axis=-1, keepdims=True)
            acc = alpha * acc + p @ vj
            m_i = m_new
            l_i = l_new
        out[i : i + bi] = acc / l_i
    return out
"""

BUGGY_FLASH_CODE = VALID_FLASH_CODE.replace(
    "scale = 1.0 / math.sqrt(d)",
    "scale = 1.0  # BUG: missing 1/sqrt(d)",
)

SUBTLE_N30_BUG_FLASH = VALID_FLASH_CODE.replace(
    "    n, d = q.shape\n",
    (
        "    n, d = q.shape\n"
        "    if n == 37:\n"
        "        return np.zeros((n, v.shape[1]), dtype=np.float64)\n"
    ),
)


def test_cassette_record_replay_and_tamper_detection(tmp_path: Path) -> None:
    cassette = tmp_path / "run.jsonl"
    session = CassetteSession(cassette)
    p1 = session.wrap(
        ScriptedLLMProvider(
            "deepseek-v4p1-flash",
            [
                LLMResponse(
                    content="hello spec",
                    prompt_tokens=10,
                    completion_tokens=5,
                    model="deepseek-v4p1-flash",
                )
            ],
        )
    )
    p2 = session.wrap(
        ScriptedLLMProvider(
            "qwen3p8-2p4t-a95b",
            [
                LLMResponse(
                    content="redteam ok",
                    prompt_tokens=12,
                    completion_tokens=6,
                    model="qwen3p8-2p4t-a95b",
                )
            ],
        )
    )

    msg_a = [LLMMessage(role="user", content="Extract spec")]
    msg_b = [LLMMessage(role="user", content="Break candidate")]
    assert p1.chat(msg_a, role="spec").content == "hello spec"
    assert p2.chat(msg_b, role="redteam").content == "redteam ok"

    replayer = ReplayLLMProvider(cassette, strict=True)
    assert replayer.chat(msg_a, role="spec").content == "hello spec"
    assert replayer.chat(msg_b, role="redteam").content == "redteam ok"

    tampered = ReplayLLMProvider(cassette, strict=True)
    with pytest.raises(PaperForgeError) as exc_info:
        tampered.chat([LLMMessage(role="user", content="MODIFIED")], role="spec")
    assert exc_info.value.code == "CASSETTE_MISMATCH"


def test_orchestrator_records_repair_diffs_and_redteam_audit(tmp_path: Path) -> None:
    cassette = tmp_path / "fa_test.jsonl"
    session = CassetteSession(cassette)

    imp = ScriptedLLMProvider(
        "deepseek-v4p1-flash",
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="s1",
                        name="submit_mechanism_spec",
                        arguments={
                            "summary": "Tiled online-softmax FlashAttention",
                            "key_equations": ["O_i = acc / l_i"],
                            "edge_cases": ["dv != d", "causal -inf tiles", "O(N) memory"],
                            "complexity_claim": "O(N) memory",
                        },
                    )
                ],
                prompt_tokens=100,
                completion_tokens=40,
                model="deepseek-v4p1-flash",
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="i1",
                        name="write_and_verify",
                        arguments={"hypothesis": "Initial tiled draft", "code": BUGGY_FLASH_CODE},
                    )
                ],
                prompt_tokens=200,
                completion_tokens=80,
                model="deepseek-v4p1-flash",
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="i2",
                        name="write_and_verify",
                        arguments={"hypothesis": "Add 1/sqrt(d) scaling", "code": VALID_FLASH_CODE},
                    )
                ],
                prompt_tokens=250,
                completion_tokens=85,
                model="deepseek-v4p1-flash",
            ),
        ],
    )
    rt = ScriptedLLMProvider(
        "qwen3p8-2p4t-a95b",
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="r1",
                        name="probe_adversarial_case",
                        arguments={
                            "rationale": "Test ragged causal N=31 with block_size=5",
                            "params": {
                                "n": 31,
                                "d": 5,
                                "dv": 7,
                                "block_size": 5,
                                "causal": True,
                                "logit_scale": 50.0,
                                "seed": 9,
                            },
                        },
                    ),
                    ToolCall(id="r2", name="run_ast_mutation_audit", arguments={}),
                ],
                prompt_tokens=150,
                completion_tokens=50,
                model="qwen3p8-2p4t-a95b",
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="r3",
                        name="submit_redteam_report",
                        arguments={
                            "verdict": "PASS",
                            "summary": "Survived ragged causal probe and AST mutation audit.",
                            "findings": [],
                        },
                    )
                ],
                prompt_tokens=180,
                completion_tokens=40,
                model="qwen3p8-2p4t-a95b",
            ),
        ],
    )

    runs_dir = tmp_path / "runs"
    traj, receipt = run_paperforge_pipeline(
        PROJECT_ROOT,
        "flash-attention",
        mode="live",
        implementer_provider=session.wrap(imp),
        redteam_provider=session.wrap(rt),
        cassette_path=str(cassette),
        runs_dir=runs_dir,
    )

    assert receipt.verdict == "PASS"
    assert receipt.verification.scaling is not None and receipt.verification.scaling.passed
    assert receipt.verification.mutations is not None
    assert receipt.verification.mutations.kill_rate >= 0.75
    assert traj.terminated_reason == "COMPLETED"
    imp_steps = [s for s in traj.steps if s.agent_role == "implementer"]
    assert len(imp_steps) == 2
    assert imp_steps[1].diff_from_previous is not None
    assert "-    scale = 1.0  # BUG: missing 1/sqrt(d)" in imp_steps[1].diff_from_previous

    replay_provider = ReplayLLMProvider(cassette, strict=True)
    traj_replay, receipt_replay = run_paperforge_pipeline(
        PROJECT_ROOT,
        "flash-attention",
        mode="replay",
        implementer_provider=replay_provider,
        redteam_provider=replay_provider,
        cassette_path=str(cassette),
        runs_dir=runs_dir,
    )
    assert receipt_replay.verdict == "PASS"
    assert traj_replay.final_code == traj.final_code
    assert len(traj_replay.steps) == len(traj.steps)
    lines = [json.loads(line) for line in cassette.read_text().splitlines() if line.strip()]
    assert len(lines) == 5


def test_budget_exhaustion_and_human_rejection(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    provider_reject = ScriptedLLMProvider(
        "deepseek-v4p1-flash",
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="s1",
                        name="submit_mechanism_spec",
                        arguments={
                            "summary": "FlashAttention",
                            "key_equations": [],
                            "edge_cases": [],
                            "complexity_claim": "O(N)",
                        },
                    )
                ]
            )
        ],
    )
    traj_rej, receipt_rej = run_paperforge_pipeline(
        PROJECT_ROOT,
        "flash-attention",
        mode="live",
        implementer_provider=provider_reject,
        approval_callback=lambda _spec: False,
        runs_dir=runs_dir,
    )
    assert traj_rej.human_approved is False
    assert traj_rej.terminated_reason == "HUMAN_REJECTED"
    assert receipt_rej.verdict == "FAIL"

    provider_budget = ScriptedLLMProvider(
        "deepseek-v4p1-flash",
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="s1",
                        name="submit_mechanism_spec",
                        arguments={
                            "summary": "FlashAttention",
                            "key_equations": [],
                            "edge_cases": [],
                            "complexity_claim": "O(N)",
                        },
                    )
                ]
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="i1",
                        name="write_and_verify",
                        arguments={"hypothesis": "Buggy", "code": BUGGY_FLASH_CODE},
                    )
                ]
            ),
        ],
    )
    traj_bud, receipt_bud = run_paperforge_pipeline(
        PROJECT_ROOT,
        "flash-attention",
        mode="live",
        implementer_provider=provider_budget,
        budget_config=BudgetConfig(max_steps=2),
        runs_dir=runs_dir,
    )
    assert traj_bud.terminated_reason == "BUDGET_EXHAUSTED"
    assert receipt_bud.verdict == "FAIL"


def test_redteam_break_triggers_repair_cycle(tmp_path: Path) -> None:
    imp = ScriptedLLMProvider(
        "deepseek-v4p1-flash",
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="s1",
                        name="submit_mechanism_spec",
                        arguments={
                            "summary": "FlashAttention",
                            "key_equations": [],
                            "edge_cases": ["N=37"],
                            "complexity_claim": "O(N)",
                        },
                    )
                ]
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="i1",
                        name="write_and_verify",
                        arguments={"hypothesis": "Initial FA", "code": SUBTLE_N30_BUG_FLASH},
                    )
                ]
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="rep1",
                        name="write_and_verify",
                        arguments={"hypothesis": "Remove n==37 bug", "code": VALID_FLASH_CODE},
                    )
                ]
            ),
        ],
    )
    rt = ScriptedLLMProvider(
        "qwen3p8-2p4t-a95b",
        [
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="rt1",
                        name="probe_adversarial_case",
                        arguments={
                            "rationale": "Probe N=37 outside Hypothesis bound 23",
                            "params": {
                                "n": 37,
                                "d": 5,
                                "dv": 5,
                                "block_size": 7,
                                "causal": True,
                                "logit_scale": 10.0,
                                "seed": 5,
                            },
                        },
                    )
                ]
            ),
            LLMResponse(
                tool_calls=[
                    ToolCall(
                        id="rt2",
                        name="submit_redteam_report",
                        arguments={
                            "verdict": "BREAK",
                            "summary": "Broke at N=37",
                            "findings": ["Returns zeros for N == 37"],
                        },
                    )
                ]
            ),
        ],
    )

    traj, receipt = run_paperforge_pipeline(
        PROJECT_ROOT,
        "flash-attention",
        mode="live",
        implementer_provider=imp,
        redteam_provider=rt,
        runs_dir=tmp_path / "runs",
    )
    assert receipt.verdict == "PASS"
    roles = [s.agent_role for s in traj.steps]
    assert "redteam" in roles
    assert "repair" in roles
    assert traj.redteam_findings.get("verdict") == "BREAK"
    repair_steps = [s for s in traj.steps if s.agent_role == "repair"]
    assert repair_steps[0].diff_from_previous is not None
