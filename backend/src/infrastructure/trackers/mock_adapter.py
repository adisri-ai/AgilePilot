import json
from pathlib import Path
from domain.models import RefinedStorySummary


class MockTrackerAdapter:
    """Writes approved tickets to a local JSON file instead of Jira."""

    def __init__(self, export_dir: str = "./exported_sprints"):
        self._dir = Path(export_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def export_stories(self, run_id: str, stories: list[RefinedStorySummary]) -> list[str]:
        output_file = self._dir / f"sprint_{run_id}.json"
        payload = [s.model_dump() for s in stories]
        output_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return [f"LOCAL-{s.story.id}" for s in stories]