"""Agent execution budgets, step tracking, unified diffs, and code extraction helpers."""

from __future__ import annotations

import difflib
import re
import time

from ..errors import PaperForgeError
from ..models import BudgetConfig

PYTHON_FENCE_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL)


class BudgetTracker:
    """Enforces hard step, token, and wall-clock limits across an agent run."""

    def __init__(self, config: BudgetConfig | None = None) -> None:
        self.config = config or BudgetConfig()
        self.started_monotonic = time.monotonic()
        self.steps_used = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @property
    def wall_seconds(self) -> float:
        return time.monotonic() - self.started_monotonic

    def check_before_step(self, role: str) -> None:
        if self.steps_used >= self.config.max_steps:
            raise PaperForgeError(
                "BUDGET_EXHAUSTED",
                f"Step budget exhausted ({self.steps_used}/{self.config.max_steps}) at '{role}'.",
            )
        if self.total_tokens >= self.config.max_tokens:
            raise PaperForgeError(
                "BUDGET_EXHAUSTED",
                (
                    f"Token budget exhausted ({self.total_tokens}/{self.config.max_tokens}) "
                    f"at '{role}'."
                ),
            )
        if self.wall_seconds >= self.config.max_wall_seconds:
            raise PaperForgeError(
                "BUDGET_EXHAUSTED",
                (
                    f"Wall-clock budget exhausted ({self.wall_seconds:.1f}s/"
                    f"{self.config.max_wall_seconds}s)."
                ),
            )

    def record_turn(self, prompt_tokens: int, completion_tokens: int) -> None:
        self.steps_used += 1
        self.prompt_tokens += max(0, prompt_tokens)
        self.completion_tokens += max(0, completion_tokens)


def unified_code_diff(previous: str | None, current: str, label: str = "candidate.py") -> str:
    """Produce a compact unified diff between consecutive candidate attempts."""
    prev_lines = (previous or "").splitlines(keepends=True)
    curr_lines = current.splitlines(keepends=True)
    diff = difflib.unified_diff(
        prev_lines,
        curr_lines,
        fromfile=f"a/{label}",
        tofile=f"b/{label}",
        n=3,
    )
    return "".join(diff)


def extract_python_code(text: str) -> str | None:
    """Extract Python source from a fenced block if an LLM skipped tool wrapping."""
    matches = PYTHON_FENCE_RE.findall(text)
    if matches:
        return matches[-1].strip() + "\n"
    if "def " in text and "import " in text:
        return text.strip() + "\n"
    return None
