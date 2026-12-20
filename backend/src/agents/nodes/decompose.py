from domain.ports import LLMProvider
from domain.models import DraftStoriesOutput
from agents.state import SprintGraphState
from agents.prompts.pm import PM_SYSTEM_PROMPT


def make_decompose_node(llm: LLMProvider):
    def decompose_prd(state: SprintGraphState) -> dict:
        result = llm.generate_structured(
            system_prompt=PM_SYSTEM_PROMPT,
            user_prompt=f"PRD:\n{state['prd_text']}",
            schema=DraftStoriesOutput,
        )
        return {
            "stories": result.stories,
            "debate_round": 0,
            "status": "reviewed",
        }

    return decompose_prd