from pathlib import Path
from unittest.mock import patch

from paperlab.catalog import list_papers
from paperlab.web import execute_demo, render_index, render_result

ROOT = Path(__file__).resolve().parents[2]


def test_index_lists_pack_and_demo_action() -> None:
    page = render_index(list_papers(ROOT))

    assert "Attention Is All You Need" in page
    assert 'action="/demo/transformer-attention"' in page
    assert "No network or model is used" in page


def test_demo_output_is_escaped() -> None:
    with patch("paperlab.web.run_demo", side_effect=_fake_demo):
        output, exit_code = execute_demo(ROOT, "transformer-attention")
    page = render_result("transformer-attention", output, exit_code)

    assert "Complete: transformer-attention" in page
    assert "&lt;unsafe&gt;" in page
    assert "<unsafe>" not in page


def _fake_demo(project_root: Path, slug: str) -> int:
    print(f"{project_root.name}: {slug}: <unsafe>")
    return 0
