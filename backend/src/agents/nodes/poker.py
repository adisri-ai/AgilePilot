from domain.ports import LLMProvider
from domain.models import PokerVotesOutput
from agents.state import SprintGraphState
from agents.prompts.poker import POKER_SYSTEM_PROMPT

DEV_ROLES = ("Backend", "Frontend", "DevOps")


def make_poker_debate_node(llm: LLMProvider):
    """Runs one round of Planning Poker across Backend, Frontend, and DevOps personas."""

    def poker_round(state: SprintGraphState) -> dict:
        stories_text = "\n\n".join(
            f"[{s.id}] {s.title}\n{s.description}\nCriteria: {s.acceptance_criteria}"
            for s in state["stories"]
        )
        prev_votes = state.get("poker_votes", [])
        prev_context = (
            "\nPrevious round votes:\n"
            + "\n".join(f"- {v.story_id} | {v.role}: {v.points} pts ({v.reasoning})" for v in prev_votes)
            if prev_votes
            else "This is Round 1. Give your independent estimate."
        )

        new_votes = []
        for role in DEV_ROLES:
            res = llm.generate_structured(
                system_prompt=POKER_SYSTEM_PROMPT.format(role=role),
                user_prompt=f"Stories:\n{stories_text}\n\n{prev_context}",
                schema=PokerVotesOutput,
            )
            new_votes.extend([v.model_copy(update={"role": role}) for v in res.votes])

        return {
            "poker_votes": new_votes,
            "debate_round": state.get("debate_round", 0) + 1,
        }

    return poker_round