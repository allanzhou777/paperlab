import platform
import subprocess
from pathlib import Path

from .errors import PaperLabError
from .models import Provenance


def collect_provenance(project_root: Path, *, require_clean: bool = True) -> Provenance:
    commit = _git(project_root, "rev-parse", "HEAD").strip()
    status = _git(project_root, "status", "--porcelain", "--untracked-files=all")
    clean = not status.strip()
    if require_clean and not clean:
        raise PaperLabError("DIRTY_TREE", "the PaperLab repository has uncommitted changes")
    return Provenance(
        commit=commit,
        clean=clean,
        python_version=platform.python_version(),
        platform=platform.platform(),
    )


def _git(project_root: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise PaperLabError(
            "CONTRACT_INVALID", f"Git state is unavailable: {completed.stderr.strip()}"
        )
    return completed.stdout
