"""Typed LLM message, tool schema, and provider protocol."""

from __future__ import annotations

from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

from ..models import ToolCall


class LLMMessage(BaseModel):
    """Normalized chat message across OpenAI-compatible, Ollama, and Anthropic providers."""

    role: Literal["system", "user", "assistant", "tool"]
    content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_call_id: str | None = None
    name: str | None = None


class ToolSpec(BaseModel):
    """JSON-schema tool definition passed to an LLM."""

    name: str
    description: str
    parameters: dict[str, Any]


class LLMResponse(BaseModel):
    """Normalized response returned by any LLMProvider."""

    content: str = ""
    reasoning_content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = ""
    latency_ms: float = 0.0
    finish_reason: str = "stop"


class LLMProvider(Protocol):
    """Swappable seam between live model APIs and offline VCR replay cassettes."""

    @property
    def provider_name(self) -> str: ...

    @property
    def model_name(self) -> str: ...

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[ToolSpec] | None = None,
        *,
        role: str = "agent",
    ) -> LLMResponse: ...
