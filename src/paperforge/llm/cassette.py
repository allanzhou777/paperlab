"""Content-addressed JSONL VCR cassette recording and deterministic offline replay."""

from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
from typing import Any

from ..errors import PaperForgeError
from ..provenance import utc_now
from .protocol import LLMMessage, LLMProvider, LLMResponse, ToolSpec


def compute_request_hash(
    role: str,
    messages: list[LLMMessage],
    tools: list[ToolSpec] | None,
) -> str:
    """Compute canonical SHA-256 of the role, chat messages, and tool schemas."""
    payload = {
        "role": role,
        "messages": [m.model_dump() for m in messages],
        "tools": [t.model_dump() for t in (tools or [])],
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(encoded).hexdigest()


class CassetteSession:
    """Shared JSONL cassette sink allowing multiple model providers to record sequentially."""

    def __init__(self, cassette_path: Path) -> None:
        self.cassette_path = cassette_path
        self.cassette_path.parent.mkdir(parents=True, exist_ok=True)
        self.cassette_path.write_text("", encoding="utf-8")
        self._turn_index = 0

    def next_turn_index(self) -> int:
        idx = self._turn_index
        self._turn_index += 1
        return idx

    def wrap(self, provider: LLMProvider) -> RecordingLLMProvider:
        return RecordingLLMProvider(provider, self.cassette_path, session=self)


class RecordingLLMProvider:
    """Wraps a live LLMProvider and writes every turn to a JSONL cassette."""

    def __init__(
        self,
        inner: LLMProvider,
        cassette_path: Path,
        *,
        session: CassetteSession | None = None,
    ) -> None:
        self._inner = inner
        self._cassette_path = cassette_path
        self._session = session
        if session is None:
            self._cassette_path.parent.mkdir(parents=True, exist_ok=True)
            self._cassette_path.write_text("", encoding="utf-8")
        self._local_turn_index = 0

    @property
    def provider_name(self) -> str:
        return self._inner.provider_name

    @property
    def model_name(self) -> str:
        return self._inner.model_name

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[ToolSpec] | None = None,
        *,
        role: str = "agent",
    ) -> LLMResponse:
        req_hash = compute_request_hash(role, messages, tools)
        response = self._inner.chat(messages, tools, role=role)
        turn_idx = (
            self._session.next_turn_index() if self._session is not None else self._local_turn_index
        )
        if self._session is None:
            self._local_turn_index += 1
        entry: dict[str, Any] = {
            "schema_version": 1,
            "turn_index": turn_idx,
            "agent_role": role,
            "provider": self._inner.provider_name,
            "model": self._inner.model_name,
            "request_sha256": req_hash,
            "recorded_at": utc_now(),
            "response": response.model_dump(),
        }
        with self._cassette_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, sort_keys=True) + "\n")
        return response


class ReplayLLMProvider:
    """Replays recorded LLM turns 100% offline with strict prompt-hash verification."""

    def __init__(
        self,
        cassette_path: Path,
        *,
        strict: bool = True,
        expected_role_filter: set[str] | None = None,
    ) -> None:
        if not cassette_path.is_file():
            raise PaperForgeError(
                "CASSETTE_NOT_FOUND",
                f"Cassette file does not exist: {cassette_path}",
            )
        self._cassette_path = cassette_path
        self._strict = strict
        self._entries: list[dict[str, Any]] = []
        for idx, line in enumerate(cassette_path.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as exc:
                raise PaperForgeError(
                    "CASSETTE_CORRUPT",
                    f"Malformed JSONL at line {idx + 1} in {cassette_path}: {exc}",
                ) from exc
            if expected_role_filter is None or entry.get("agent_role") in expected_role_filter:
                self._entries.append(entry)

        if not self._entries:
            raise PaperForgeError(
                "CASSETTE_EMPTY",
                f"No matching entries found in cassette {cassette_path}.",
            )
        self._cursor = 0

    @property
    def provider_name(self) -> str:
        return "cassette-replay"

    @property
    def model_name(self) -> str:
        first_model = self._entries[0].get("model") if self._entries else None
        return str(first_model or "replay")

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[ToolSpec] | None = None,
        *,
        role: str = "agent",
    ) -> LLMResponse:
        if self._cursor >= len(self._entries):
            raise PaperForgeError(
                "CASSETTE_MISMATCH",
                (
                    f"Replay exhausted after {len(self._entries)} recorded turns "
                    f"(unexpected '{role}' call)."
                ),
            )
        entry = self._entries[self._cursor]
        recorded_role = entry.get("agent_role")
        if self._strict and recorded_role != role:
            raise PaperForgeError(
                "CASSETTE_MISMATCH",
                f"Turn {self._cursor}: expected role '{recorded_role}', got '{role}'.",
            )
        req_hash = compute_request_hash(role, messages, tools)
        if self._strict and entry.get("request_sha256") != req_hash:
            raise PaperForgeError(
                "CASSETTE_MISMATCH",
                f"Turn {self._cursor} ({role}): request SHA-256 mismatch "
                f"(cassette={str(entry.get('request_sha256'))[:12]}, "
                f"actual={req_hash[:12]}). Prompt or tool schema drifted!",
            )
        self._cursor += 1
        return LLMResponse.model_validate(entry["response"])
