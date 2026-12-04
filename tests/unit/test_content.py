from pathlib import Path

from paperlab.content import check_objective, load_study_content

ROOT = Path(__file__).resolve().parents[2]


def test_transformer_question_pack_is_reviewed_and_complete() -> None:
    content = load_study_content(ROOT, "transformer-attention")

    assert content.paper_id == "vaswani-2017-transformer"
    assert len(content.questions) == 27
    assert sum(question.answer_type == "prediction" for question in content.questions) == 3
    assert all(
        question.source["url"].startswith("https://arxiv.org/") for question in content.questions
    )
    formula_questions = [question for question in content.questions if question.formula]
    assert len(formula_questions) >= 18
    assert all(question.formula["page"] >= 3 for question in formula_questions)
    assert all(question.formula["reference"] for question in formula_questions)
    assert all(question.choices is None for question in formula_questions if question.lab is None)


def test_only_objective_questions_are_automatically_checked() -> None:
    questions = {
        question.id: question
        for question in load_study_content(ROOT, "transformer-attention").questions
    }

    assert check_objective(questions["architecture-02"], "b") is True
    assert check_objective(questions["architecture-02"], "A") is False
    assert check_objective(questions["oracle-07"], "0.669762") is True
    assert check_objective(questions["oracle-07"], "not a number") is False
    assert check_objective(questions["motivation-01"], "free prose") is None
    assert check_objective(questions["prediction-13"], "a prediction") is None
    assert check_objective(questions["storage-prediction-14"], "4") is True
