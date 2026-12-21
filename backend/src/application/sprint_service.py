import json
import uuid
from typing import Iterator
from domain.models import RefinedStorySummary, UserStory
from domain.ports import IssueTracker


class SprintService:
    def __init__(
        self,
        graph,
        tracker: IssueTracker,
        event_bus=None,
        job_queue=None,
    ):
        self._graph = graph
        self._tracker = tracker
        self._event_bus = event_bus
        self._job_queue = job_queue
        # Stores pending PRD text + tenant context for runs started via SSE streaming
        self._pending_prds: dict[str, tuple[str, int, str | None, str | None]] = {}

    @staticmethod
    def _thread_id(
        run_id: str,
        user_id: str | None = None,
        project_id: str | None = None,
    ) -> str:
        """Scopes LangGraph checkpoints by user and project for multi-tenant isolation."""
        if user_id and project_id:
            return f"{user_id}:{project_id}:{run_id}"
        return run_id

    def _build_initial_state(self, prd_text: str, max_debate_rounds: int = 2) -> dict:
        return {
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
            "version": 1,
        }

    def start_refinement(
        self,
        prd_text: str,
        max_debate_rounds: int = 2,
        user_id: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        run_id = str(uuid.uuid4())[:8]
        thread_id = self._thread_id(run_id, user_id, project_id)
        config = {"configurable": {"thread_id": thread_id}}
        initial_state = self._build_initial_state(prd_text, max_debate_rounds)
        self._graph.invoke(initial_state, config=config)
        return self.get_run(run_id, user_id=user_id, project_id=project_id)

    def init_stream_run(
        self,
        prd_text: str,
        max_debate_rounds: int = 2,
        user_id: str | None = None,
        project_id: str | None = None,
    ) -> str:
        """Creates a run_id. Enqueues to Redis if job_queue is configured, else runs in-process on /stream."""
        run_id = str(uuid.uuid4())[:8]
        if self._job_queue is not None:
            self._job_queue.enqueue(
                {
                    "run_id": run_id,
                    "prd_text": prd_text,
                    "max_debate_rounds": max_debate_rounds,
                    "user_id": user_id,
                    "project_id": project_id,
                }
            )
        else:
            self._pending_prds[run_id] = (prd_text, max_debate_rounds, user_id, project_id)
        return run_id

    def stream_run(self, run_id: str) -> Iterator[str]:
        """Yields Server-Sent Events (SSE) from Redis Pub/Sub (worker mode) or in-process execution."""
        if self._event_bus is not None and run_id not in self._pending_prds:
            channel = f"run:{run_id}:events"
            yield from self._event_bus.subscribe(channel, stop_events={"complete", "error"})
            return

        if run_id not in self._pending_prds:
            yield self._format_sse("error", {"message": f"No pending stream for run '{run_id}'"})
            return

        prd_text, max_debate_rounds, user_id, project_id = self._pending_prds.pop(run_id)
        thread_id = self._thread_id(run_id, user_id, project_id)
        config = {"configurable": {"thread_id": thread_id}}
        initial_state = self._build_initial_state(prd_text, max_debate_rounds)

        yield self._format_sse("started", {"run_id": run_id, "message": "Pipeline initialized"})

        try:
            for update in self._graph.stream(initial_state, config=config, stream_mode="updates"):
                for node_name in update.keys():
                    yield self._format_sse("node_update", {"node": node_name, "run_id": run_id})

            final_data = self.get_run(run_id, user_id=user_id, project_id=project_id)
            yield self._format_sse("complete", final_data)
        except Exception as exc:
            yield self._format_sse("error", {"message": str(exc)})

    def update_story(
        self,
        run_id: str,
        story_id: str,
        title: str | None = None,
        description: str | None = None,
        acceptance_criteria: list[str] | None = None,
        final_points: int | None = None,
        expected_version: int | None = None,
        user_id: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        """Human-in-the-Loop edit with Optimistic Concurrency Control."""
        thread_id = self._thread_id(run_id, user_id, project_id)
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self._graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise KeyError(f"Run '{run_id}' not found")

        vals = snapshot.values
        current_version = vals.get("version", 1)
        if expected_version is not None and expected_version != current_version:
            raise ValueError(
                f"Version conflict: expected {expected_version}, current is {current_version}. Refresh and retry."
            )

        stories: list[UserStory] = list(vals.get("stories", []))
        updated_stories: list[UserStory] = []
        found = False

        for s in stories:
            if s.id == story_id:
                found = True
                updated_stories.append(
                    s.model_copy(
                        update={
                            "title": title if title is not None else s.title,
                            "description": description if description is not None else s.description,
                            "acceptance_criteria": (
                                acceptance_criteria
                                if acceptance_criteria is not None
                                else s.acceptance_criteria
                            ),
                        }
                    )
                )
            else:
                updated_stories.append(s)

        if not found:
            raise KeyError(f"Story '{story_id}' not found in run '{run_id}'")

        state_patch: dict = {
            "stories": updated_stories,
            "version": current_version + 1,
        }

        if final_points is not None:
            pts_map = dict(vals.get("final_points", {}))
            pts_map[story_id] = final_points
            state_patch["final_points"] = pts_map

        # Apply the human edits to the paused graph state
        self._graph.update_state(config, state_patch)
        return self.get_run(run_id, user_id=user_id, project_id=project_id)

    def get_run(
        self,
        run_id: str,
        user_id: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        thread_id = self._thread_id(run_id, user_id, project_id)
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = self._graph.get_state(config)
        if not snapshot or not snapshot.values:
            raise KeyError(f"Run '{run_id}' not found")

        vals = snapshot.values
        summaries = self._build_summaries(vals)
        return {
            "run_id": run_id,
            "user_id": user_id,
            "project_id": project_id,
            "status": vals.get("status", "unknown"),
            "debate_round": vals.get("debate_round", 0),
            "needs_spike_ids": vals.get("needs_spike_ids", []),
            "stories": [s.model_dump() for s in summaries],
            "awaiting_approval": bool(snapshot.next),
            "version": vals.get("version", 1),
        }

    def approve_and_export(
        self,
        run_id: str,
        user_id: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        thread_id = self._thread_id(run_id, user_id, project_id)
        config = {"configurable": {"thread_id": thread_id}}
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
    def _format_sse(event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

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