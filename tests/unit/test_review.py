from datetime import UTC, datetime, timedelta
from pathlib import Path

from paperlab.review import ReviewQueue


def test_review_interval_depends_on_observed_result(tmp_path: Path) -> None:
    queue = ReviewQueue(tmp_path, "paper")
    queue.schedule("incorrect", objective_passed=False, self_assessment=None)
    queue.schedule("partial", objective_passed=None, self_assessment="partial")
    queue.schedule("correct", objective_passed=True, self_assessment=None)

    payload = queue._load()
    intervals = {item["question_id"]: item["interval_days"] for item in payload["items"]}
    assert intervals == {"incorrect": 1, "partial": 3, "correct": 7}

    assert queue.due_ids(datetime.now(UTC)) == set()
    assert queue.due_ids(datetime.now(UTC) + timedelta(days=8)) == {
        "incorrect",
        "partial",
        "correct",
    }
