from core.config import Settings
from domain.ports import LLMProvider
from infrastructure.llm.adapters import GroqLLMAdapter
from infrastructure.llm.rate_limiter import InMemoryTokenBucket, RedisTokenBucket, RateLimiter
from infrastructure.llm.resilient_adapter import ResilientLLMAdapter


def create_rate_limiter(settings: Settings) -> RateLimiter:
    refill_per_sec = settings.groq_rpm_limit / 60.0
    if settings.rate_limiter_backend == "redis":
        return RedisTokenBucket(
            redis_url=settings.redis_url,
            capacity=settings.groq_rpm_limit,
            refill_per_second=refill_per_sec,
        )
    return InMemoryTokenBucket(
        capacity=settings.groq_rpm_limit,
        refill_per_second=refill_per_sec,
    )


def create_llm_provider(
    settings: Settings,
    tier: str = "reasoning",  # "reasoning" | "fast"
    rate_limiter: RateLimiter | None = None,
) -> LLMProvider:
    if settings.llm_provider == "mock":
        raise ValueError("Inject FakeLLMProvider directly for mock/test runs.")

    limiter = rate_limiter or create_rate_limiter(settings)
    primary_model = (
        settings.groq_reasoning_model if tier == "reasoning" else settings.groq_fast_model
    )
    primary = GroqLLMAdapter(api_key=settings.groq_api_key, model=primary_model)
    fallback = GroqLLMAdapter(api_key=settings.groq_api_key, model=settings.groq_fallback_model)

    return ResilientLLMAdapter(
        primary=primary,
        fallback=fallback,
        primary_model_name=primary_model,
        fallback_model_name=settings.groq_fallback_model,
        rate_limiter=limiter,
    )