import json
from datetime import datetime, timedelta, timezone
from typing import Protocol
import threading

class IdempotencyStore(Protocol):
    def get(self, key: str, endpoint: str) -> tuple[int, dict] | None: ...
    def save(self, key: str, endpoint: str, status_code: int, body: dict, ttl_seconds: int) -> None: ...


class InMemoryIdempotencyStore:
    """Thread-safe zero-dependency store used for local dev and pytest."""

    def __init__(self):
        self._store: dict[tuple[str, str], tuple[int, dict, datetime]] = {}
        self._locks: dict[tuple[str, str], threading.Lock] = {}
        self._global_lock = threading.Lock()

    def get_lock(self, key: str, endpoint: str) -> threading.Lock:
        with self._global_lock:
            return self._locks.setdefault((key, endpoint), threading.Lock())

    def get(self, key: str, endpoint: str) -> tuple[int, dict] | None:
        entry = self._store.get((key, endpoint))
        if not entry:
            return None
        status_code, body, expires_at = entry
        if datetime.now(timezone.utc) >= expires_at:
            self._store.pop((key, endpoint), None)
            return None
        return status_code, body

    def save(self, key: str, endpoint: str, status_code: int, body: dict, ttl_seconds: int) -> None:
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        self._store[(key, endpoint)] = (status_code, body, expires_at)
class PostgresIdempotencyStore:
    """Durable idempotency store backed by PostgreSQL."""

    def __init__(self, database_url: str):
        from psycopg_pool import ConnectionPool

        self._pool = ConnectionPool(
            conninfo=database_url,
            max_size=5,
            kwargs={"autocommit": True},
        )

    def get(self, key: str, endpoint: str) -> tuple[int, dict] | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT response_status, response_body
                    FROM idempotency_keys
                    WHERE idempotency_key = %s
                      AND endpoint = %s
                      AND expires_at > NOW()
                    """,
                    (key, endpoint),
                )
                row = cur.fetchone()
                if not row:
                    return None
                return row[0], row[1]

    def save(self, key: str, endpoint: str, status_code: int, body: dict, ttl_seconds: int) -> None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO idempotency_keys (
                        idempotency_key, endpoint, response_status, response_body, expires_at
                    )
                    VALUES (%s, %s, %s, %s::jsonb, NOW() + make_interval(secs => %s))
                    ON CONFLICT (idempotency_key, endpoint) DO NOTHING
                    """,
                    (key, endpoint, status_code, json.dumps(body), ttl_seconds),
                )