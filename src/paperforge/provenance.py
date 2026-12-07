"""Git and runtime provenance helpers."""

from __future__ import annotations

import platform
import subprocess
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import numpy as np

from .errors import PaperForgeError
from .models import Provenance


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65_536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_provenance(project_root: Path, *, require_clean: bool = False) -> Provenance:
    commit = _git_or_fallback(project_root, "rev-parse", "HEAD") or "uncommitted"
    status = _git_or_fallback(project_root, "status", "--porcelain", "--untracked-files=all")
    clean = (status is not None) and (not status.strip())
    if require_clean and not clean:
        raise PaperForgeError(
            "DIRTY_TREE",
            "Repository has uncommitted changes; clean state required for strict provenance.",
            {"git_status": status},
        )
    return Provenance(
        commit=commit,
        clean=clean,
        python_version=platform.python_version(),
        numpy_version=np.__version__,
        platform=platform.platform(),
        recorded_at=utc_now(),
    )


def _git_or_fallback(project_root: Path, *arguments: str) -> str | None:
    completed = subprocess.run(
        ["git", *arguments],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()
