from domain.models import UserStory, PokerVote
from agents.nodes.consensus import evaluate_consensus


def test_consensus_reached_when_votes_are_close():
    state = {
        "stories": [UserStory(id="US-1", title="Test", description="desc")],
        "poker_votes": [
            PokerVote(story_id="US-1", role="Backend", points=3, reasoning="ok"),
            PokerVote(story_id="US-1", role="Frontend", points=2, reasoning="easy"),
            PokerVote(story_id="US-1", role="DevOps", points=3, reasoning="standard"),
        ],
        "debate_round": 1,
        "max_debate_rounds": 2,
    }
    res = evaluate_consensus(state)
    assert res["consensus_reached"] is True
    assert res["needs_spike_ids"] == []
    assert res["final_points"]["US-1"] == 3


def test_consensus_loops_when_spread_exceeds_two_steps():
    state = {
        "stories": [UserStory(id="US-1", title="Test", description="desc")],
        "poker_votes": [
            PokerVote(story_id="US-1", role="Backend", points=8, reasoning="complex"),
            PokerVote(story_id="US-1", role="Frontend", points=2, reasoning="simple form"),
        ],
        "debate_round": 1,
        "max_debate_rounds": 2,
    }
    res = evaluate_consensus(state)
    assert res["consensus_reached"] is False
    assert res["needs_spike_ids"] == ["US-1"]