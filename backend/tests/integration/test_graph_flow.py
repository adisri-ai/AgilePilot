from langgraph.checkpoint.memory import MemorySaver
from agents.graph_builder import build_sprint_graph
from application.sprint_service import SprintService
from infrastructure.trackers.mock_adapter import MockTrackerAdapter


def test_full_graph_pauses_for_approval_and_exports(fake_llm, tmp_path):
    graph = build_sprint_graph(llm=fake_llm, checkpointer=MemorySaver(), max_debate_rounds=2)
    tracker = MockTrackerAdapter(export_dir=str(tmp_path))
    service = SprintService(graph=graph, tracker=tracker)

    run = service.start_refinement("Users should be able to reset their password securely.")
    assert run["awaiting_approval"] is True
    assert len(run["stories"]) == 1
    assert len(run["stories"][0]["findings"]) == 3  # QA, Security, UX ran in parallel

    approval = service.approve_and_export(run["run_id"])
    assert approval["status"] == "approved"
    assert approval["exported_keys"] == ["LOCAL-US-1"]