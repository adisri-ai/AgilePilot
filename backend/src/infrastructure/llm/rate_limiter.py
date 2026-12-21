import time
from typing import Protocol


# Atomic Redis Lua script: refills tokens based on elapsed time and consumes `requested` tokens.
TOKEN_BUCKET_LUA = """
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local requested = tonumber(ARGV[3])
local now = tonumber(ARGV[4])
local ttl = tonumber(ARGV[5])

local data = redis.call("HMGET", key, "tokens", "last_refill")
local tokens = tonumber(data[1])
local last_refill = tonumber(data[2])

if tokens == nil then
    tokens = capacity
    last_refill = now
end

local elapsed = math.max(0, now - last_refill)
tokens = math.min(capacity, tokens + (elapsed * refill_rate))

if tokens >= requested then
    tokens = tokens - requested
    redis.call("HMSET", key, "tokens", tokens, "last_refill", now)
    redis.call("EXPIRE", key, ttl)
    return {1, 0}
else
    local missing = requested - tokens
    local wait_seconds = missing / refill_rate
    redis.call("HMSET", key, "tokens", tokens, "last_refill", now)
    redis.call("EXPIRE", key, ttl)
    return {0, wait_seconds}
end
"""


class RateLimiter(Protocol):
    def acquire(self, bucket_key: str, tokens: int = 1) -> tuple[bool, float]:
        """Returns (allowed, retry_after_seconds)."""
        ...


class InMemoryTokenBucket:
    """Zero-dependency token bucket for local dev and pytest."""

    def __init__(self, capacity: int, refill_per_second: float):
        self._capacity = capacity
        self._refill_rate = refill_per_second
        self._buckets: dict[str, tuple[float, float]] = {}

    def acquire(self, bucket_key: str, tokens: int = 1) -> tuple[bool, float]:
        now = time.monotonic()
        current, last_refill = self._buckets.get(bucket_key, (float(self._capacity), now))
        elapsed = max(0.0, now - last_refill)
        current = min(float(self._capacity), current + elapsed * self._refill_rate)

        if current >= tokens:
            self._buckets[bucket_key] = (current - tokens, now)
            return True, 0.0

        wait_seconds = (tokens - current) / self._refill_rate
        self._buckets[bucket_key] = (current, now)
        return False, wait_seconds


class RedisTokenBucket:
    """Distributed atomic token bucket backed by Redis + Lua."""

    def __init__(self, redis_url: str, capacity: int, refill_per_second: float, ttl_seconds: int = 120):
        import redis

        self._client = redis.from_url(redis_url, decode_responses=True)
        self._script = self._client.register_script(TOKEN_BUCKET_LUA)
        self._capacity = capacity
        self._refill_rate = refill_per_second
        self._ttl = ttl_seconds

    def acquire(self, bucket_key: str, tokens: int = 1) -> tuple[bool, float]:
        now = time.time()
        allowed, wait_seconds = self._script(
            keys=[f"ratelimit:{bucket_key}"],
            args=[self._capacity, self._refill_rate, tokens, now, self._ttl],
        )
        return bool(int(allowed)), float(wait_seconds)