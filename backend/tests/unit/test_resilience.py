from infrastructure.llm.rate_limiter import InMemoryTokenBucket
from infrastructure.llm.resilient_adapter import ResilientLLMAdapter


class FailingLLM:
    def generate_structured(self, system_prompt, user_prompt, schema):
        raise RuntimeError("429 Rate Limit Exceeded")


class SucceedingLLM:
    def generate_structured(self, system_prompt, user_prompt, schema):
        return {"ok": True, "source": "fallback"}


def test_token_bucket_blocks_after_capacity():
    bucket = InMemoryTokenBucket(capacity=2, refill_per_second=0.01)
    assert bucket.acquire("groq:test", tokens=1)[0] is True
    assert bucket.acquire("groq:test", tokens=1)[0] is True
    allowed, wait_secs = bucket.acquire("groq:test", tokens=1)
    assert allowed is False
    assert wait_secs > 0


def test_resilient_adapter_falls_back_on_primary_failure():
    limiter = InMemoryTokenBucket(capacity=10, refill_per_second=10.0)
    adapter = ResilientLLMAdapter(
        primary=FailingLLM(),
        fallback=SucceedingLLM(),
        primary_model_name="primary-model",
        fallback_model_name="fallback-model",
        rate_limiter=limiter,
        failure_threshold=2,
    )
    result = adapter.generate_structured("sys", "user", dict)
    assert result == {"ok": True, "source": "fallback"}