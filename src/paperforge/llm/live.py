"""Live HTTP adapters for Ollama, OpenAI-compatible endpoints, and Anthropic."""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from typing import Any

import httpx

from ..errors import PaperForgeError
from ..models import ToolCall
from .protocol import LLMMessage, LLMProvider, LLMResponse, ToolSpec

THINK_TAG_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL)
FENCED_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


class OpenAICompatibleProvider:
    """Adapter for Ollama (/v1), OpenAI, OpenRouter, or any OpenAI-compatible chat API."""

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:11434/v1",
        api_key: str = "ollama",
        model: str = "qwen3.6:latest",
        provider_label: str = "ollama",
        timeout_seconds: float = 180.0,
        temperature: float = 0.1,
        disable_thinking: bool = False,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._provider_label = provider_label
        self._timeout = timeout_seconds
        self._temperature = temperature
        self._disable_thinking = disable_thinking

    @property
    def provider_name(self) -> str:
        return self._provider_label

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
        del role
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [_to_openai_message(m) for m in messages],
            "temperature": self._temperature,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]
            payload["tool_choice"] = "auto"
        if self._disable_thinking and self._provider_label == "ollama":
            payload["think"] = False

        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        started = time.monotonic()
        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise PaperForgeError(
                "LLM_TIMEOUT",
                f"LLM request timed out after {self._timeout:g}s ({self._model}).",
            ) from exc
        except httpx.HTTPError as exc:
            raise PaperForgeError(
                "LLM_UNREACHABLE",
                f"Failed to reach LLM endpoint {self._base_url}: {exc}",
            ) from exc

        latency_ms = (time.monotonic() - started) * 1000.0
        if resp.status_code in {401, 403}:
            raise PaperForgeError(
                "LLM_AUTH_ERROR",
                f"Authentication rejected by {self._provider_label} ({resp.status_code}).",
            )
        if resp.status_code >= 400:
            raise PaperForgeError(
                "LLM_UNREACHABLE",
                f"LLM endpoint returned HTTP {resp.status_code}: {resp.text[:400]}",
            )

        try:
            data = resp.json()
            choice = data["choices"][0]
            msg = choice["message"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise PaperForgeError(
                "LLM_MALFORMED_RESPONSE",
                f"Malformed OpenAI-compatible payload: {exc}",
            ) from exc

        raw_content = msg.get("content") or ""
        reasoning = msg.get("reasoning") or msg.get("reasoning_content") or ""
        content, inline_think = _split_think_tags(raw_content)
        if inline_think:
            reasoning = "\n".join(part for part in (reasoning, inline_think) if part)

        parsed_tools = _parse_openai_tool_calls(msg.get("tool_calls"))
        if not parsed_tools and tools:
            parsed_tools = _fallback_parse_json_tool_call(
                content, {tool.name for tool in tools}
            )

        usage = data.get("usage") or {}
        return LLMResponse(
            content=content,
            reasoning_content=reasoning,
            tool_calls=parsed_tools,
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            model=str(data.get("model") or self._model),
            latency_ms=round(latency_ms, 2),
            finish_reason=str(choice.get("finish_reason") or "stop"),
        )


class AnthropicProvider:
    """Native Anthropic Messages API (/v1/messages) adapter with tool use."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
        base_url: str = "https://api.anthropic.com",
        timeout_seconds: float = 180.0,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds

    @property
    def provider_name(self) -> str:
        return "anthropic"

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
        del role
        system_parts = [m.content for m in messages if m.role == "system" and m.content]
        conv: list[dict[str, Any]] = []
        for m in messages:
            if m.role == "system":
                continue
            if m.role == "tool":
                conv.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": m.tool_call_id or "tool_0",
                                "content": m.content,
                            }
                        ],
                    }
                )
            elif m.role == "assistant" and m.tool_calls:
                blocks: list[dict[str, Any]] = []
                if m.content:
                    blocks.append({"type": "text", "text": m.content})
                for tc in m.tool_calls:
                    blocks.append(
                        {
                            "type": "tool_use",
                            "id": tc.id,
                            "name": tc.name,
                            "input": tc.arguments,
                        }
                    )
                conv.append({"role": "assistant", "content": blocks})
            else:
                conv.append({"role": m.role, "content": m.content})

        payload: dict[str, Any] = {
            "model": self._model,
            "max_tokens": 4096,
            "messages": conv,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)
        if tools:
            payload["tools"] = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.parameters,
                }
                for t in tools
            ]

        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

        started = time.monotonic()
        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    f"{self._base_url}/v1/messages",
                    headers=headers,
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            raise PaperForgeError("LLM_TIMEOUT", f"Anthropic request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise PaperForgeError("LLM_UNREACHABLE", f"Anthropic unreachable: {exc}") from exc

        latency_ms = (time.monotonic() - started) * 1000.0
        if resp.status_code in {401, 403}:
            raise PaperForgeError("LLM_AUTH_ERROR", "Anthropic API key rejected.")
        if resp.status_code >= 400:
            raise PaperForgeError(
                "LLM_UNREACHABLE",
                f"Anthropic HTTP {resp.status_code}: {resp.text[:400]}",
            )

        data = resp.json()
        text_parts: list[str] = []
        tool_calls: list[ToolCall] = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                tool_calls.append(
                    ToolCall(
                        id=str(block.get("id") or f"call_{uuid.uuid4().hex[:8]}"),
                        name=str(block.get("name")),
                        arguments=dict(block.get("input") or {}),
                    )
                )
        usage = data.get("usage") or {}
        return LLMResponse(
            content="\n".join(text_parts).strip(),
            tool_calls=tool_calls,
            prompt_tokens=int(usage.get("input_tokens", 0) or 0),
            completion_tokens=int(usage.get("output_tokens", 0) or 0),
            model=str(data.get("model") or self._model),
            latency_ms=round(latency_ms, 2),
            finish_reason=str(data.get("stop_reason") or "end_turn"),
        )


def create_live_provider(
    provider: str,
    model: str | None = None,
    *,
    base_url: str | None = None,
    timeout_seconds: float = 180.0,
) -> LLMProvider:
    """Construct a configured live LLMProvider from CLI/UI settings."""
    norm = provider.lower().strip()
    if norm == "fireworks":
        api_key = _resolve_env_or_dotenv("FIREWORKS_API_KEY", "fireworks_api_key")
        if not api_key:
            raise PaperForgeError(
                "LLM_AUTH_ERROR",
                "FIREWORKS_API_KEY is not set in environment or local .env.",
            )
        return OpenAICompatibleProvider(
            base_url=base_url or "https://api.fireworks.ai/inference/v1",
            api_key=api_key,
            model=model or "accounts/fireworks/models/deepseek-v4p1-flash",
            provider_label="fireworks",
            timeout_seconds=timeout_seconds,
        )
    if norm == "ollama":
        return OpenAICompatibleProvider(
            base_url=base_url or os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
            api_key="ollama",
            model=model or "gemma4:latest",
            provider_label="ollama",
            timeout_seconds=timeout_seconds,
        )
    if norm == "openai":
        api_key = _resolve_env_or_dotenv("OPENAI_API_KEY")
        if not api_key:
            raise PaperForgeError("LLM_AUTH_ERROR", "OPENAI_API_KEY is not set.")
        return OpenAICompatibleProvider(
            base_url=base_url or "https://api.openai.com/v1",
            api_key=api_key,
            model=model or "gpt-4o-mini",
            provider_label="openai",
            timeout_seconds=timeout_seconds,
        )
    if norm == "anthropic":
        api_key = _resolve_env_or_dotenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise PaperForgeError("LLM_AUTH_ERROR", "ANTHROPIC_API_KEY is not set.")
        return AnthropicProvider(
            api_key=api_key,
            model=model or "claude-sonnet-4-20250514",
            timeout_seconds=timeout_seconds,
        )
    raise PaperForgeError("LLM_CONFIG_INVALID", f"Unsupported provider '{provider}'.")


def _resolve_env_or_dotenv(*names: str) -> str:
    for name in names:
        val = os.environ.get(name)
        if val:
            return val.strip()
    from pathlib import Path

    env_file = Path.cwd() / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            if k.strip() in names:
                return v.strip().strip("\"'")
    return ""


def _to_openai_message(msg: LLMMessage) -> dict[str, Any]:
    out: dict[str, Any] = {"role": msg.role, "content": msg.content}
    if msg.role == "assistant" and msg.tool_calls:
        out["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
            }
            for tc in msg.tool_calls
        ]
    if msg.role == "tool":
        out["tool_call_id"] = msg.tool_call_id or "call_0"
        if msg.name:
            out["name"] = msg.name
    return out


def _parse_openai_tool_calls(raw_calls: Any) -> list[ToolCall]:
    if not isinstance(raw_calls, list):
        return []
    parsed: list[ToolCall] = []
    for item in raw_calls:
        if not isinstance(item, dict):
            continue
        fn = item.get("function") or {}
        name = fn.get("name")
        if not name:
            continue
        raw_args = fn.get("arguments", "{}")
        if isinstance(raw_args, str):
            try:
                args = json.loads(raw_args) if raw_args.strip() else {}
            except json.JSONDecodeError:
                args = {"_raw_malformed": raw_args}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            args = {}
        parsed.append(
            ToolCall(
                id=str(item.get("id") or f"call_{uuid.uuid4().hex[:8]}"),
                name=str(name),
                arguments=args if isinstance(args, dict) else {"value": args},
            )
        )
    return parsed


def _split_think_tags(text: str) -> tuple[str, str]:
    thinks = [m.strip() for m in THINK_TAG_RE.findall(text) if m.strip()]
    cleaned = THINK_TAG_RE.sub("", text).strip()
    return cleaned, "\n".join(thinks)


def _fallback_parse_json_tool_call(text: str, valid_names: set[str]) -> list[ToolCall]:
    """Parse {"tool": "...", "arguments": {...}} JSON blocks emitted by local models."""
    candidates: list[str] = [m.group(1) for m in FENCED_JSON_RE.finditer(text)]
    stripped = text.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        candidates.append(stripped)
    for raw in candidates:
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        name = obj.get("tool") or obj.get("name")
        args = obj.get("arguments") if "arguments" in obj else obj.get("input", {})
        if isinstance(name, str) and name in valid_names and isinstance(args, dict):
            return [
                ToolCall(
                    id=f"fallback_{uuid.uuid4().hex[:8]}",
                    name=name,
                    arguments=args,
                )
            ]
    return []
