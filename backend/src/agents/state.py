import operator
from typing import Annotated, TypedDict
from domain.models import UserStory, ReviewFinding, PokerVote


class SprintGraphState(TypedDict):
    prd_text: str
    stories: list[UserStory]
    # Parallel reviewer nodes append safely using operator.add
    findings: Annotated[list[ReviewFinding], operator.add]
    # Poker debate nodes append/replace votes per round
    poker_votes: list[PokerVote]
    debate_round: int
    max_debate_rounds: int
    consensus_reached: bool
    needs_spike_ids: list[str]
    final_points: dict[str, int]
    status: str