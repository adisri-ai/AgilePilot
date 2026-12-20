from collections import defaultdict
from agents.state import SprintGraphState

FIBONACCI = [1, 2, 3, 5, 8, 13]


def evaluate_consensus(state: SprintGraphState) -> dict:
    """Checks Fibonacci index spread across roles per story."""
    votes_by_story: dict[str, list[int]] = defaultdict(list)
    for vote in state.get("poker_votes", []):
        votes_by_story[vote.story_id].append(vote.points)

    needs_spike_ids: list[str] = []
    final_points: dict[str, int] = {}

    for story in state["stories"]:
        pts = votes_by_story.get(story.id, [3])
        indices = [FIBONACCI.index(p) for p in pts if p in FIBONACCI]
        spread = (max(indices) - min(indices)) if indices else 0

        # If engineers disagree by more than 2 Fibonacci steps (e.g. 2 vs 8)
        if spread > 2:
            needs_spike_ids.append(story.id)

        # Conservative estimate: pick the highest median/mode or max-ish index
        sorted_pts = sorted(pts)
        final_points[story.id] = sorted_pts[len(sorted_pts) // 2]

    max_rounds = state.get("max_debate_rounds", 2)
    reached = len(needs_spike_ids) == 0 or state.get("debate_round", 0) >= max_rounds

    return {
        "consensus_reached": reached,
        "needs_spike_ids": needs_spike_ids,
        "final_points": final_points,
        "status": "awaiting_approval" if reached else "debating",
    }


def route_after_consensus(state: SprintGraphState) -> str:
    return "approval_gate" if state.get("consensus_reached") else "poker_debate"