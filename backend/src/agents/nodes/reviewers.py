from domain.ports import LLMProvider
from domain.models import ReviewOutput
from agents.state import SprintGraphState
from agents.prompts.reviewers import REVIEW_STRATEGIES


def make_reviewer_node(llm: LLMProvider, role: str):
    """Single reusable factory for QA, Security, and UX nodes (Open/Closed Principle)."""
    system_prompt = REVIEW_STRATEGIES[role]

    def review_node(state: SprintGraphState) -> dict:
        stories_text = "\n\n".join(
            f"[{s.id}] {s.title}\n{s.description}\nCriteria: {s.acceptance_criteria}"
            for s in state["stories"]
        )
        result = llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=f"Review these user stories:\n\n{stories_text}\n\nReturn at most 3 concise findings (1 sentence each).",
            schema=ReviewOutput,
        )
        # Ensure role tag matches the strategy
        normalized = [f.model_copy(update={"role": role}) for f in result.findings]
        return {"findings": normalized}

    return review_node