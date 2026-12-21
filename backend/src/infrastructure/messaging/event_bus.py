import json
from typing import Iterator, Protocol


class EventBus(Protocol):
    def publish(self, channel: str, event: str, data: dict) -> None: ...
    def subscribe(self, channel: str, stop_events: set[str]) -> Iterator[str]: ...


class InMemoryEventBus:
    """Used for local dev and pytest."""

    def __init__(self):
        self._events: dict[str, list[str]] = {}

    def publish(self, channel: str, event: str, data: dict) -> None:
        msg = f"event: {event}\ndata: {json.dumps(data)}\n\n"
        self._events.setdefault(channel, []).append(msg)

    def subscribe(self, channel: str, stop_events: set[str]) -> Iterator[str]:
        for msg in self._events.get(channel, []):
            yield msg


class RedisEventBus:
    """Real-time Pub/Sub bridge between background workers and FastAPI SSE endpoints."""

    def __init__(self, redis_url: str):
        import redis

        self._client = redis.from_url(redis_url, decode_responses=True)

    def publish(self, channel: str, event: str, data: dict) -> None:
        payload = json.dumps({"event": event, "data": data})
        self._client.publish(channel, payload)

    def subscribe(self, channel: str, stop_events: set[str] | None = None) -> Iterator[str]:
        stop_events = stop_events or {"complete", "error"}
        pubsub = self._client.pubsub()
        pubsub.subscribe(channel)
        try:
            for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                parsed = json.loads(message["data"])
                event = parsed["event"]
                data = parsed["data"]
                yield f"event: {event}\ndata: {json.dumps(data)}\n\n"
                if event in stop_events:
                    break
        finally:
            pubsub.unsubscribe(channel)
            pubsub.close()