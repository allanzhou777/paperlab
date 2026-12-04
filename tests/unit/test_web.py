import shutil
from pathlib import Path
from unittest.mock import patch

from paperlab.catalog import list_papers
from paperlab.tutor import (
    continue_tutor,
    load_tutor,
    run_prediction,
    start_prediction_lab,
    start_tutor,
    submit_answer,
)
from paperlab.web import execute_demo, render_index, render_result, render_tutor

ROOT = Path(__file__).resolve().parents[2]


def test_index_lists_pack_and_demo_action() -> None:
    page = render_index(list_papers(ROOT))

    assert "Attention Is All You Need" in page
    assert 'action="/demo/transformer-attention"' in page
    assert 'action="/tutor/transformer-attention/start"' in page
    assert "Start varied Socratic quiz" in page
    assert "Open 128 → 256 prediction lab" in page
    assert 'action="/tutor/transformer-attention/masking/start"' in page
    assert "No network or model is used" in page


def test_index_lists_resumable_web_sessions(tmp_path: Path) -> None:
    pack = tmp_path / "papers" / "transformer-attention"
    pack.parent.mkdir()
    shutil.copytree(ROOT / "papers" / "transformer-attention", pack)
    created = start_prediction_lab(tmp_path, "transformer-attention", surface="web")
    submit_answer(tmp_path, "transformer-attention", created["session_id"], "B", 5)

    page = render_index(list_papers(tmp_path), tmp_path)

    assert "Saved sessions" in page
    assert "1 submitted attempt" in page
    assert f"/tutor/transformer-attention/{created['session_id']}" in page
    assert "not pushed to GitHub or backed up automatically" in page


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


def test_tutor_renders_one_question_without_revealing_answer() -> None:
    paper = next(paper for paper in list_papers(ROOT) if paper.slug == "transformer-attention")
    created = start_tutor(ROOT, paper.slug)
    content, session = load_tutor(ROOT, paper.slug, created["session_id"])

    page = render_tutor(paper, content, session)

    assert "Which statement best describes" in page
    assert f'action="/tutor/{paper.slug}/{created["session_id"]}/answer"' in page
    assert "Reviewed answer" not in page
    assert "Evidence map" in page
    assert "selected from 27-question bank" in page


def test_formula_question_renders_math_latex_and_exact_paper_citation() -> None:
    paper = next(paper for paper in list_papers(ROOT) if paper.slug == "transformer-attention")
    created = start_tutor(ROOT, paper.slug)
    content, session = load_tutor(ROOT, paper.slug, created["session_id"])
    session["question_order"] = ["equation-04"]
    session["position"] = 0

    page = render_tutor(paper, content, session, ROOT)

    assert "Formula in the paper" in page
    assert '<math display="block"' in page
    assert "PDF p. 4 · Equation (1)" in page
    assert "https://arxiv.org/pdf/1706.03762#page=4" in page
    assert "LaTeX source" in page
    assert "\\operatorname{Attention}" in page
    assert "Explain Equation (1) in order" in page
    assert '<textarea id="answer"' in page
    assert 'type="radio" name="answer"' not in page
    assert "Use those weights to sum the value vectors" not in page


def test_tutor_wrong_objective_answer_shows_probe_not_answer() -> None:
    paper = next(paper for paper in list_papers(ROOT) if paper.slug == "transformer-attention")
    created = start_tutor(ROOT, paper.slug)
    content, session = submit_answer(ROOT, paper.slug, created["session_id"], "A", 4)

    page = render_tutor(paper, content, session)

    assert "Try a narrower step" in page
    assert "what rules out your first choice" in page
    assert "Reviewed answer" not in page


def test_prediction_lab_shows_exact_code_but_hides_result_until_run() -> None:
    paper = next(paper for paper in list_papers(ROOT) if paper.slug == "transformer-attention")
    created = start_prediction_lab(ROOT, paper.slug)
    session_id = created["session_id"]
    content, session = load_tutor(ROOT, paper.slug, session_id)

    page = render_tutor(paper, content, session, ROOT)
    assert "What does the displayed program measure?" in page
    assert "Exact code that will run" in page
    assert "TOKEN_LENGTHS = (128, 256)" in page
    assert "Observed byte ratio" not in page

    submit_answer(ROOT, paper.slug, session_id, "B", 5)
    continue_tutor(ROOT, paper.slug, session_id)
    content, session = submit_answer(ROOT, paper.slug, session_id, "4", 5)
    locked = render_tutor(paper, content, session, ROOT)
    assert "Prediction locked" in locked
    assert "Observed byte ratio" not in locked
    assert "Reviewed answer" not in locked

    content, session = run_prediction(ROOT, paper.slug, session_id)
    result = render_tutor(paper, content, session, ROOT)
    assert "Observed byte ratio: 4.00×" in result
    assert "262,144" in result
    assert "Executed source" in result


def test_causal_mask_lab_runs_both_cases_after_prediction(tmp_path: Path) -> None:
    slug = "transformer-attention"
    shutil.copytree(ROOT / "papers" / slug, tmp_path / "papers" / slug)
    paper = list_papers(tmp_path)[0]
    session = start_prediction_lab(tmp_path, slug, experiment_id="two-token-mask")
    session_id = session["session_id"]
    content, session = load_tutor(tmp_path, slug, session_id)
    question_page = render_tutor(paper, content, session, tmp_path)
    assert "What changes between the two runs?" in question_page
    assert "two_token_mask.py" in question_page

    submit_answer(tmp_path, slug, session_id, "B", 5)
    content, session = continue_tutor(tmp_path, slug, session_id)
    assert "What number will token 1 output" in render_tutor(paper, content, session, tmp_path)

    content, session = submit_answer(tmp_path, slug, session_id, "6", 5)
    locked_page = render_tutor(paper, content, session, tmp_path)
    assert "Run with and without the mask" in locked_page
    assert "Reviewed answer" not in locked_page
    assert "Observed token 1 output" not in locked_page

    content, session = run_prediction(tmp_path, slug, session_id)
    result_page = render_tutor(paper, content, session, tmp_path)
    assert "Prediction differed from the result" in result_page
    assert "<td>Mask off</td><td>0.5</td><td>0.5</td><td>6</td>" in result_page
    assert "<td>Mask on</td><td>1</td><td>0</td><td>2</td>" in result_page
    _, session = continue_tutor(tmp_path, slug, session_id)
    assert session["view"] == "complete"


def _fake_demo(project_root: Path, slug: str) -> int:
    print(f"{project_root.name}: {slug}: <unsafe>")
    return 0
