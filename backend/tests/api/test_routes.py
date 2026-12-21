from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import MemorySaver
from main import create_app
from core.config import Settings
from core.container import Container
from agents.graph_builder import build_sprint_graph
from application.sprint_service import SprintService
from infrastructure.trackers.mock_adapter import MockTrackerAdapter
from infrastructure.persistence.idempotency import InMemoryIdempotencyStore
from infrastructure.persistence.repositories import InMemoryWorkspaceRepository


def _build_test_client(fake_llm, tmp_path) -> TestClient:
    container = object.__new__(Container)
    container.settings = Settings(llm_provider="mock", groq_api_key="test")
    container.llm = fake_llm
    container.tracker = MockTrackerAdapter(export_dir=str(tmp_path))
    container.checkpointer = MemorySaver()
    container.idempotency_store = InMemoryIdempotencyStore()
    container.workspace_repo = InMemoryWorkspaceRepository()
    container.graph = build_sprint_graph(
        llm=fake_llm,
        checkpointer=container.checkpointer,
        max_debate_rounds=2,
    )
    container.sprint_service = SprintService(graph=container.graph, tracker=container.tracker)
    app = create_app(container=container)
    return TestClient(app)


def test_create_get_edit_and_approve_run(fake_llm, tmp_path):
    with _build_test_client(fake_llm, tmp_path) as client:
        # 1. POST /runs
        create_res = client.post(
            "/api/v1/runs",
            json={"prd_text": "Users should be able to reset their password securely."},
        )
        assert create_res.status_code == 200
        data = create_res.json()
        run_id = data["run_id"]
        assert data["awaiting_approval"] is True
        assert len(data["stories"]) == 1

        # 2. GET /runs/{run_id}
        get_res = client.get(f"/api/v1/runs/{run_id}")
        assert get_res.status_code == 200
        assert get_res.json()["run_id"] == run_id

        # 3. PATCH /runs/{run_id}/stories/US-1 (HITL Edit)
        patch_res = client.patch(
            f"/api/v1/runs/{run_id}/stories/US-1",
            json={"title": "Password Reset (Edited)", "final_points": 5},
        )
        assert patch_res.status_code == 200
        edited_story = patch_res.json()["stories"][0]
        assert edited_story["story"]["title"] == "Password Reset (Edited)"
        assert edited_story["final_points"] == 5

        # 4. POST /runs/{run_id}/approve
        approve_res = client.post(f"/api/v1/runs/{run_id}/approve")
        assert approve_res.status_code == 200
        assert approve_res.json()["status"] == "approved"
        assert approve_res.json()["exported_keys"] == ["LOCAL-US-1"]


def test_get_and_approve_nonexistent_run_returns_404(fake_llm, tmp_path):
    with _build_test_client(fake_llm, tmp_path) as client:
        assert client.get("/api/v1/runs/does-not-exist").status_code == 404
        assert client.post("/api/v1/runs/does-not-exist/approve").status_code == 404


def test_create_run_idempotency_returns_same_run(fake_llm, tmp_path):
    with _build_test_client(fake_llm, tmp_path) as client:
        headers = {"Idempotency-Key": "idem-test-123"}
        res1 = client.post(
            "/api/v1/runs",
            headers=headers,
            json={"prd_text": "Users should be able to reset their password securely."},
        )
        res2 = client.post(
            "/api/v1/runs",
            headers=headers,
            json={"prd_text": "Users should be able to reset their password securely."},
        )
        assert res1.status_code == 200
        assert res2.status_code == 200
        assert res1.json()["run_id"] == res2.json()["run_id"]