from core.config import Settings
from domain.ports import LLMProvider
from infrastructure.llm.adapters import GroqLLMAdapter


def create_llm_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "groq":
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
        return GroqLLMAdapter(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
        )
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")