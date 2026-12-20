import uuid
from domain.models import RefinedStorySummary
from domain.ports import IssueTracker


class SprintService:
    def __init__(self, graph, tracker: IssueTracker):
        self._graph = graph
        self._tracker = tracker

    def start_refinement(self, prd_text: str, max_debate_rounds: int = 2) -> dict:
        run_id = str(uuid.uuid4())[:8]
        config = {"configurable": {"thread_id": run_id}}

        initial_state = {
            "prd_text": prd_text,
            "stories": [],
            "findings": [],
            "poker_votes": [],
            "debate_round": 0,
            "max_debate_rounds": max_debate_rounds,
            "consensus_reached": False,
            "needs_spike_ids": [],
            "final_points": {},
            "status": "running",
        }
        self._graph.invoke(initial_state, config=config)
        return self.get_run(run_id)

    def get_run(self, run_id: str) -> dict:
        config = {"configurable": {"thread_id": run_id}}
        snapshot = self._graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise KeyError(f"Run '{run_id}' not found")

        vals = snapshot.values
        summaries = self._build_summaries(vals)
        return {
            "run_id": run_id,
            "status": vals.get("status", "unknown"),
            "debate_round": vals.get("debate_round", 0),
            "needs_spike_ids": vals.get("needs_spike_ids", []),
            "stories": [s.model_dump() for s in summaries],
            "awaiting_approval": bool(snapshot.next),
        }

    def approve_and_export(self, run_id: str) -> dict:
        config = {"configurable": {"thread_id": run_id}}
        snapshot = self._graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise KeyError(f"Run '{run_id}' not found")

        # Resume the interrupted graph past approval_gate
        self._graph.invoke(None, config=config)
        updated = self._graph.get_state(config).values
        summaries = self._build_summaries(updated)
        exported_keys = self._tracker.export_stories(run_id, summaries)

        return {
            "run_id": run_id,
            "status": "approved",
            "exported_keys": exported_keys,
        }

    @staticmethod
    def _build_summaries(vals: dict) -> list[RefinedStorySummary]:
        stories = vals.get("stories", [])
        findings = vals.get("findings", [])
        votes = vals.get("poker_votes", [])
        points = vals.get("final_points", {})
        spikes = set(vals.get("needs_spike_ids", []))

        return [
            RefinedStorySummary(
                story=s,
                findings=[f for f in findings if f.story_id == s.id],
                votes=[v for v in votes if v.story_id == s.id],
                final_points=points.get(s.id, 3),
                needs_spike=s.id in spikes,
            )
            for s in stories
        ]