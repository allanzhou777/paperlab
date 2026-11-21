import os
import subprocess
from pathlib import Path

import pytest

from paperlab.errors import PaperLabError
from paperlab.provenance import collect_provenance


def test_clean_and_dirty_git_states(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-b", "main")
    tracked = tmp_path / "tracked.txt"
    tracked.write_text("committed\n")
    _git(tmp_path, "add", "tracked.txt")
    _git(tmp_path, "commit", "-m", "initial")

    provenance = collect_provenance(tmp_path)
    assert provenance.clean is True
    assert len(provenance.commit) == 40

    tracked.write_text("dirty\n")
    with pytest.raises(PaperLabError) as caught:
        collect_provenance(tmp_path)

    assert caught.value.reason_code == "DIRTY_TREE"


def _git(directory: Path, *arguments: str) -> None:
    environment = {
        **os.environ,
        "GIT_AUTHOR_NAME": "PaperLab Test",
        "GIT_AUTHOR_EMAIL": "paperlab@example.invalid",
        "GIT_COMMITTER_NAME": "PaperLab Test",
        "GIT_COMMITTER_EMAIL": "paperlab@example.invalid",
    }
    subprocess.run(
        ["git", *arguments],
        cwd=directory,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )
