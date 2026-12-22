import time
from typing import Type, TypeVar
from pydantic import BaseModel
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

T = TypeVar("T", bound=BaseModel)


class GroqLLMAdapter:
    """Concrete LLMProvider using langchain-groq with simple backoff for free-tier limits."""

    def __init__(self, api_key: str, model: str, max_retries: int = 3):
        self._client = ChatGroq(
            api_key=api_key,
            model=model,
            temperature=0.2,
            max_tokens=450,
        )
        self._max_retries = max_retries

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        structured_llm = self._client.with_structured_output(schema)
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        last_err: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                return structured_llm.invoke(messages)
            except Exception as exc:
                last_err = exc
                time.sleep(1.5 * (attempt + 1))

        raise RuntimeError(f"Groq call failed after {self._max_retries} retries: {last_err}")