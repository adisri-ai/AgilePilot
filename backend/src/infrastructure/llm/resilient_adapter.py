import logging
import time
from domain.ports import LLMProvider
from infrastructure.llm.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class ResilientLLMAdapter:
    """Decorates primary + fallback LLMProviders with Token Bucket limiting and a Circuit Breaker."""

    def __init__(
        self,
        primary: LLMProvider,
        fallback: LLMProvider,
        primary_model_name: str,
        fallback_model_name: str,
        rate_limiter: RateLimiter,
        failure_threshold: int = 3,
        recovery_timeout_seconds: int = 60,
        max_wait_seconds: float = 3.0,
    ):
        self._primary = primary
        self._fallback = fallback
        self._primary_name = primary_model_name
        self._fallback_name = fallback_model_name
        self._limiter = rate_limiter
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout_seconds
        self._max_wait = max_wait_seconds

        # Circuit breaker state per model
        self._failures = 0
        self._opened_at: float | None = None

    def _is_circuit_open(self) -> bool:
        if self._opened_at is None:
            return False
        if (time.monotonic() - self._opened_at) >= self._recovery_timeout:
            # Half-open: allow one trial request
            self._opened_at = None
            self._failures = 0
            return False
        return True

    def _record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def _record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self._failure_threshold:
            self._opened_at = time.monotonic()
            logger.warning(
                "Circuit OPEN for model %s after %d consecutive failures",
                self._primary_name,
                self._failures,
            )

    def _try_acquire(self, model_name: str) -> bool:
        allowed, wait_seconds = self._limiter.acquire(f"groq:{model_name}:rpm", tokens=1)
        if allowed:
            return True
        if wait_seconds <= self._max_wait:
            time.sleep(wait_seconds)
            allowed, _ = self._limiter.acquire(f"groq:{model_name}:rpm", tokens=1)
            return allowed
        return False

    def generate_structured(self, system_prompt: str, user_prompt: str, schema):
        if not self._is_circuit_open() and self._try_acquire(self._primary_name):
            try:
                result = self._primary.generate_structured(system_prompt, user_prompt, schema)
                self._record_success()
                return result
            except Exception as exc:
                self._record_failure()
                logger.warning("Primary model %s failed (%s). Failing over to %s.", self._primary_name, exc, self._fallback_name)

        # Fallback path
        self._try_acquire(self._fallback_name)
        return self._fallback.generate_structured(system_prompt, user_prompt, schema)