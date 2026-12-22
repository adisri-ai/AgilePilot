import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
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
from infrastructure.llm.rate_limiter import InMemoryTokenBucket
from infrastructure.llm.resilient_adapter import ResilientLLMAdapter


def _build_client(fake_llm, tmp_path) -> TestClient:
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
    return TestClient(create_app(container=container))


def test_idempotency_blocks_50_concurrent_duplicates(fake_llm, tmp_path):
    """Test A: Fires 50 concurrent POST /runs requests with the same Idempotency-Key."""
    with _build_client(fake_llm, tmp_path) as client:
        headers = {"Idempotency-Key": "bench-idem-key"}
        payload = {"prd_text": "Users need SSO login with Google and audit logs."}

        def send_request(_):
            return client.post("/api/v1/runs", headers=headers, json=payload)

        with ThreadPoolExecutor(max_workers=10) as pool:
            responses = list(pool.map(send_request, range(50)))

        run_ids = {r.json()["run_id"] for r in responses}
        assert all(r.status_code == 200 for r in responses)
        assert len(run_ids) == 1
        print(f"\n[Benchmark A] 50 concurrent requests -> 1 unique run_id: {run_ids.pop()}")


def test_rate_limiter_and_circuit_breaker_under_burst():
    """Test B: Simulates a 60-call burst (above 25 RPM cap) + injected 429 failures."""
    limiter = InMemoryTokenBucket(capacity=25, refill_per_second=25 / 60.0)
    allowed_count = 0
    blocked_count = 0

    for _ in range(60):
        allowed, _ = limiter.acquire("groq:llama-3.3-70b-versatile:rpm", tokens=1)
        if allowed:
            allowed_count += 1
        else:
            blocked_count += 1

    assert allowed_count == 25
    assert blocked_count == 35
    print(f"\n[Benchmark B1] Burst of 60 calls -> {allowed_count} allowed, {blocked_count} throttled")

    class FailingPrimary:
        def generate_structured(self, system_prompt, user_prompt, schema):
            raise RuntimeError("429 Too Many Requests")

    class HealthyFallback:
        def generate_structured(self, system_prompt, user_prompt, schema):
            return {"ok": True}

    adapter = ResilientLLMAdapter(
        primary=FailingPrimary(),
        fallback=HealthyFallback(),
        primary_model_name="primary",
        fallback_model_name="fallback",
        rate_limiter=InMemoryTokenBucket(capacity=100, refill_per_second=100.0),
        failure_threshold=3,
    )

    results = [adapter.generate_structured("sys", "usr", dict) for _ in range(20)]
    assert len(results) == 20
    assert all(r["ok"] is True for r in results)
    print("[Benchmark B2] 20 calls during simulated 429 outage -> 0 crashes (100% failed over)")


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_BENCHMARK") != "1",
    reason="Set RUN_LIVE_BENCHMARK=1 to measure real Groq end-to-end latency.",
)
def test_live_e2e_groq_latency():
    """Test C: Measures real PRD-to-sprint-backlog refinement time with Groq."""
    container = Container()
    start = time.perf_counter()
    result = container.sprint_service.start_refinement(
        "Users should be able to reset their password via email with expiring one-time links."
    )
    elapsed = time.perf_counter() - start
    assert result["awaiting_approval"] is True
    print(f"\n[Benchmark C] Live Groq E2E refinement completed in {elapsed:.2f}s")