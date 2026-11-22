import json
from datetime import UTC, datetime, timedelta
from pathlib import Path


class ReviewQueue:
    def __init__(self, project_root: Path, slug: str) -> None:
        self.path = project_root / ".paperlab" / "review" / f"{slug}.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def schedule(
        self,
        question_id: str,
        *,
        objective_passed: bool | None,
        self_assessment: str | None,
    ) -> None:
        if objective_passed is not None:
            result = "correct" if objective_passed else "incorrect"
        else:
            result = self_assessment or "partial"
        interval_days = {"incorrect": 1, "partial": 3, "correct": 7}[result]
        now = datetime.now(UTC)
        payload = self._load()
        items = {item["question_id"]: item for item in payload["items"]}
        items[question_id] = {
            "question_id": question_id,
            "last_result": result,
            "last_reviewed_at": _format(now),
            "interval_days": interval_days,
            "due_at": _format(now + timedelta(days=interval_days)),
        }
        payload["items"] = sorted(items.values(), key=lambda item: item["question_id"])
        self.path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")

    def due_ids(self, now: datetime | None = None) -> set[str]:
        current = now or datetime.now(UTC)
        return {
            item["question_id"]
            for item in self._load()["items"]
            if datetime.fromisoformat(item["due_at"]) <= current
        }

    def summary(self) -> dict:
        payload = self._load()
        return {"total": len(payload["items"]), "due": len(self.due_ids())}

    def _load(self) -> dict:
        if not self.path.exists():
            return {"schema_version": 1, "items": []}
        try:
            payload = json.loads(self.path.read_text())
        except (OSError, json.JSONDecodeError):
            return {"schema_version": 1, "items": []}
        if payload.get("schema_version") != 1 or not isinstance(payload.get("items"), list):
            return {"schema_version": 1, "items": []}
        return payload


def _format(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")
