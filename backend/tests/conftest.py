import pytest
from domain.models import (
    DraftStoriesOutput,
    UserStory,
    ReviewOutput,
    ReviewFinding,
    PokerVotesOutput,
    PokerVote,
)


class FakeLLMProvider:
    """Deterministic fake LLM for unit, integration, and API tests."""

    def generate_structured(self, system_prompt: str, user_prompt: str, schema):
        if schema is DraftStoriesOutput:
            return DraftStoriesOutput(
                stories=[
                    UserStory(
                        id="US-1",
                        title="Password Reset",
                        description="As a user, I want to reset my password so I can regain access.",
                        acceptance_criteria=["User receives email link"],
                    )
                ]
            )
        if schema is ReviewOutput:
            return ReviewOutput(
                findings=[
                    ReviewFinding(
                        story_id="US-1",
                        role="QA",
                        severity="medium",
                        comment="Missing expired token handling",
                        suggested_criterion="Show clear error if token is expired",
                    )
                ]
            )
        if schema is PokerVotesOutput:
            return PokerVotesOutput(
                votes=[
                    PokerVote(
                        story_id="US-1",
                        role="Backend",
                        points=3,
                        reasoning="Standard token flow",
                    )
                ]
            )
        raise ValueError(f"Unexpected schema: {schema}")


@pytest.fixture
def fake_llm():
    return FakeLLMProvider()