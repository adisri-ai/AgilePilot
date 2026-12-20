from typing import Protocol, TypeVar, Type
from pydantic import BaseModel
from domain.models import RefinedStorySummary

T = TypeVar("T", bound=BaseModel)


class LLMProvider(Protocol):
    """Abstract port for any LLM backend (Groq, Ollama, Mock)."""

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T: ...


class IssueTracker(Protocol):
    """Abstract port for exporting approved sprint stories (Mock JSON, Jira, GitHub)."""

    def export_stories(self, run_id: str, stories: list[RefinedStorySummary]) -> list[str]: ...