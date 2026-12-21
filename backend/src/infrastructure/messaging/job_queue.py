import json
from datetime import datetime, timezone

QUEUE_KEY = "agilepilot:jobs"
DLQ_KEY = "agilepilot:dlq"


class RedisJobQueue:
    def __init__(self, redis_url: str):
        import redis

        self._client = redis.from_url(redis_url, decode_responses=True)

    def enqueue(self, payload: dict) -> None:
        payload.setdefault("attempts", 0)
        payload.setdefault("enqueued_at", datetime.now(timezone.utc).isoformat())
        self._client.rpush(QUEUE_KEY, json.dumps(payload))

    def dequeue(self, timeout_seconds: int = 5) -> dict | None:
        item = self._client.blpop(QUEUE_KEY, timeout=timeout_seconds)
        if not item:
            return None
        _, raw = item
        return json.loads(raw)

    def send_to_dlq(self, payload: dict, error_message: str) -> None:
        dead_letter = {
            **payload,
            "error": error_message,
            "failed_at": datetime.now(timezone.utc).isoformat(),
        }
        self._client.rpush(DLQ_KEY, json.dumps(dead_letter))

    def list_dlq(self, limit: int = 50) -> list[dict]:
        items = self._client.lrange(DLQ_KEY, -limit, -1)
        return [json.loads(i) for i in items]