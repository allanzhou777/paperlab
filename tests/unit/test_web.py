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


def test_demo_questions_and_answers_render_as_bullets() -> None:
    output = """Question [numeric]: What is the result?
Replay answer: 1.5
Reviewed answer: 1.5
Why it matters: It checks the equation.

Execution contract
This run does not establish:
- Full training results.
Run verdict: PASS
"""

    page = render_result("paper", output, 0)

    assert "<h2>Question [numeric]: What is the result?</h2>" in page
    assert '<ul class="transcript">' in page
    assert "<strong>Replay answer:</strong> 1.5" in page
    assert "<strong>Run verdict:</strong> PASS" in page
    assert "<pre>" not in page


def _fake_demo(project_root: Path, slug: str) -> int:
    print(f"{project_root.name}: {slug}: <unsafe>")
    return 0
