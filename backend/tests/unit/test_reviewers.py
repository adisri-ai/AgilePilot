import pytest
from domain.models import UserStory, ReviewOutput, ReviewFinding
from agents.nodes.reviewers import make_reviewer_node


class WrongRoleFakeLLM:
    """Always returns role='QA' regardless of the requested specialist role."""

    def generate_structured(self, system_prompt: str, user_prompt: str, schema):
        return ReviewOutput(
            findings=[
                ReviewFinding(
                    story_id="US-1",
                    role="QA",
                    severity="high",
                    comment="Potential edge case",
                    suggested_criterion="Handle invalid input cleanly",
                )
            ]
        )


@pytest.mark.parametrize("expected_role", ["QA", "Security", "UX"])
def test_make_reviewer_node_normalizes_role(expected_role):
    node = make_reviewer_node(WrongRoleFakeLLM(), expected_role)
    state = {
        "stories": [
            UserStory(
                id="US-1",
                title="Password Reset",
                description="As a user, I want to reset my password.",
                acceptance_criteria=["Email is sent"],
            )
        ]
    }
    result = node(state)
    assert "findings" in result
    assert len(result["findings"]) == 1
    assert result["findings"][0].role == expected_role