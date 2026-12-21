import pytest
from types import SimpleNamespace
from domain.models import UserStory
from application.sprint_service import SprintService
from infrastructure.messaging.event_bus import InMemoryEventBus


class FakeTracker:
    def __init__(self):
        self.exported = []

    def export_stories(self, run_id: str, summaries):
        keys = [f"MOCK-{s.story.id}" for s in summaries]
        self.exported.append((run_id, keys))
        return keys


class FakeGraph:
    """Minimal in-memory fake mimicking LangGraph's checkpointer interface."""

    def __init__(self):
        self._store: dict[str, dict] = {}

    def invoke(self, state, config):
        thread_id = config["configurable"]["thread_id"]
        if state is not None:
            seeded = dict(state)
            seeded["stories"] = [
                UserStory(
                    id="US-1",
                    title="Export Invoice PDF",
                    description="Allow users to download monthly invoices.",
                    acceptance_criteria=["User can download PDF"],
                )
            ]
            seeded["final_points"] = {"US-1": 3}
            seeded["status"] = "awaiting_approval"
            self._store[thread_id] = seeded
        else:
            self._store[thread_id]["status"] = "approved"

    def stream(self, state, config, stream_mode="updates"):
        self.invoke(state, config)
        yield {"decompose_prd": {}}
        yield {"qa_review": {}}

    def get_state(self, config):
        thread_id = config["configurable"]["thread_id"]
        if thread_id not in self._store:
            return None
        vals = self._store[thread_id]
        next_nodes = ("approval_gate",) if vals.get("status") == "awaiting_approval" else ()
        return SimpleNamespace(values=vals, next=next_nodes)

    def update_state(self, config, patch):
        thread_id = config["configurable"]["thread_id"]
        self._store[thread_id].update(patch)


class FakeJobQueue:
    def __init__(self):
        self.jobs = []

    def enqueue(self, payload: dict):
        self.jobs.append(payload)


def test_multi_tenant_thread_id_isolation():
    service = SprintService(graph=FakeGraph(), tracker=FakeTracker())
    run_a = service.start_refinement("PRD A", user_id="user-1", project_id="proj-1")
    run_id = run_a["run_id"]

    # Same user/project succeeds
    fetched = service.get_run(run_id, user_id="user-1", project_id="proj-1")
    assert fetched["run_id"] == run_id

    # Different user cannot access that checkpoint
    with pytest.raises(KeyError):
        service.get_run(run_id, user_id="user-2", project_id="proj-1")


def test_optimistic_concurrency_control_increments_and_rejects_stale_version():
    service = SprintService(graph=FakeGraph(), tracker=FakeTracker())
    run = service.start_refinement("PRD Invoice")
    run_id = run["run_id"]
    assert run["version"] == 1

    # Valid edit increments version 1 -> 2
    updated = service.update_story(
        run_id=run_id,
        story_id="US-1",
        title="Updated Title",
        expected_version=1,
    )
    assert updated["version"] == 2
    assert updated["stories"][0]["story"]["title"] == "Updated Title"

    # Stale edit with old version 1 raises ValueError (409 Conflict in API)
    with pytest.raises(ValueError, match="Version conflict"):
        service.update_story(
            run_id=run_id,
            story_id="US-1",
            title="Stale Overwrite",
            expected_version=1,
        )


def test_init_stream_run_enqueues_when_job_queue_present():
    queue = FakeJobQueue()
    bus = InMemoryEventBus()
    service = SprintService(
        graph=FakeGraph(),
        tracker=FakeTracker(),
        event_bus=bus,
        job_queue=queue,
    )

    run_id = service.init_stream_run("PRD Queue", user_id="u1", project_id="p1")
    assert len(queue.jobs) == 1
    assert queue.jobs[0]["run_id"] == run_id
    assert queue.jobs[0]["user_id"] == "u1"

    bus.publish(f"run:{run_id}:events", "node_update", {"node": "qa_review", "run_id": run_id})
    events = list(service.stream_run(run_id))
    assert any("qa_review" in e for e in events)