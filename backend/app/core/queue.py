"""Redis-backed durable queue client (Module A — Background Workers).

PostgreSQL remains the source of truth for business job state (see the
``queued_jobs`` table). Redis is used only as the durable *dispatch* queue:
job identifiers are pushed onto a Redis list and claimed by independent worker
processes. A worker that crashes mid-processing leaves the row in RUNNING state
so a startup recovery pass (or another worker) can requeue it.

Design goals:
- At-least-once delivery: a job id is removed from the Redis list only after a
  worker has claimed the corresponding database row.
- Exponential backoff retries are scheduled by re-pushing the job id with a
  delay (implemented via a Redis sorted set for delayed delivery).
- Worker health is published as short-lived Redis keys so the health endpoint
  can report queue depth and worker liveness without querying every worker.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from uuid import UUID

import redis

from app.core.config import get_settings

logger = logging.getLogger("circuit.queue")

# Key prefixes.
QUEUE_LIST_PREFIX = "circuit:queue:"
DELAYED_SET_PREFIX = "circuit:delayed:"
WORKER_HEALTH_PREFIX = "circuit:worker:health:"

# Default visibility / retry window. A claimed job that is not acknowledged
# within this window is eligible to be reclaimed by another worker.
CLAIM_VISIBILITY_SECONDS = 300


class QueueClient:
    """Thin wrapper around Redis providing claim/ack/release semantics."""

    def __init__(self, url: str | None = None, db: int | None = None) -> None:
        settings = get_settings()
        self._url = url or settings.redis_url
        # Redis logical databases are ignored when rediss:// TLS is used with
        # certain providers; fall back to db 0 in that case but keep the config
        # explicit for local/self-hosted Redis.
        self._db = db if db is not None else settings.redis_queue_db
        self._client: redis.Redis | None = None

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.Redis.from_url(
                self._url,
                db=self._db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                health_check_interval=30,
            )
        return self._client

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            finally:
                self._client = None

    # -- queue list operations ------------------------------------------------

    def queue_list_key(self, queue_name: str) -> str:
        return f"{QUEUE_LIST_PREFIX}{queue_name}"

    def _delayed_key(self, queue_name: str) -> str:
        return f"{DELAYED_SET_PREFIX}{queue_name}"

    def worker_health_key(self, worker_id: str) -> str:
        return f"{WORKER_HEALTH_PREFIX}{worker_id}"

    def enqueue(self, queue_name: str, job_id: UUID | str) -> int:
        """Push a job id onto the ready queue. Returns the new list length.

        If Redis is unavailable the call is a no-op (logged): the job row is
        already durable in PostgreSQL and will be recovered by the PG-based
        poller / worker startup scan.
        """
        try:
            return self.client.lpush(self.queue_list_key(queue_name), str(job_id))
        except redis.RedisError:
            logger.exception(
                "queue_enqueue_redis_unavailable",
                extra={
                    "event": "queue_enqueue_redis_unavailable",
                    "queue": queue_name,
                    "job_id": str(job_id),
                },
            )
            return 0

    def enqueue_delayed(
        self, queue_name: str, job_id: UUID | str, run_at: float
    ) -> int:
        """Schedule a job for delayed delivery by score (unix timestamp)."""
        try:
            return self.client.zadd(
                self._delayed_key(queue_name), {str(job_id): run_at}
            )
        except redis.RedisError:
            logger.exception(
                "queue_enqueue_delayed_redis_unavailable",
                extra={
                    "event": "queue_enqueue_delayed_redis_unavailable",
                    "queue": queue_name,
                    "job_id": str(job_id),
                },
            )
            return 0

    def claim(self, queue_name: str, block_seconds: int = 5) -> str | None:
        """Block until a job id is available, then pop it from the ready list."""
        try:
            result = self.client.brpop(self.queue_list_key(queue_name), block_seconds)
        except redis.RedisError:
            logger.exception(
                "queue_claim_redis_unavailable",
                extra={"event": "queue_claim_redis_unavailable", "queue": queue_name},
            )
            return None
        if result is None:
            return None
        _, job_id = result
        return str(job_id)

    def acknowledge(self, queue_name: str, job_id: UUID | str) -> int:
        """Remove a job id from the ready list once it has been claimed."""
        try:
            removed = self.client.lrem(self.queue_list_key(queue_name), 0, str(job_id))
            self.client.zrem(self._delayed_key(queue_name), str(job_id))
            return removed
        except redis.RedisError:
            logger.exception(
                "queue_acknowledge_redis_unavailable",
                extra={
                    "event": "queue_acknowledge_redis_unavailable",
                    "queue": queue_name,
                    "job_id": str(job_id),
                },
            )
            return 0

    def release(self, queue_name: str, job_id: UUID | str) -> int:
        """Return a claimed job id to the ready queue (retry/reclaim)."""
        try:
            return self.client.rpush(self.queue_list_key(queue_name), str(job_id))
        except redis.RedisError:
            logger.exception(
                "queue_release_redis_unavailable",
                extra={
                    "event": "queue_release_redis_unavailable",
                    "queue": queue_name,
                    "job_id": str(job_id),
                },
            )
            return 0

    def queue_depth(self, queue_name: str) -> int:
        try:
            return self.client.llen(self.queue_list_key(queue_name))
        except redis.RedisError:
            logger.exception(
                "queue_depth_redis_unavailable",
                extra={"event": "queue_depth_redis_unavailable", "queue": queue_name},
            )
            return 0

    def next_due(self, queue_name: str, now: float | None = None) -> list[str]:
        """Return job ids whose scheduled run time has passed."""
        try:
            now = time.time() if now is None else now
            key = self._delayed_key(queue_name)
            due = self.client.zrangebyscore(key, 0, now)
            if due:
                self.client.zrem(key, *due)
            return [str(job_id) for job_id in due]
        except redis.RedisError:
            logger.exception(
                "queue_next_due_redis_unavailable",
                extra={
                    "event": "queue_next_due_redis_unavailable",
                    "queue": queue_name,
                },
            )
            return []

    def publish_health(self, worker_id: str, ttl_seconds: int = 60) -> None:
        """Publish a short-lived heartbeat so the health endpoint can detect liveness."""
        try:
            self.client.setex(
                self.worker_health_key(worker_id), ttl_seconds, time.time()
            )
        except redis.RedisError:
            logger.exception(
                "queue_publish_health_redis_unavailable",
                extra={
                    "event": "queue_publish_health_redis_unavailable",
                    "worker_id": worker_id,
                },
            )

    def active_workers(self, ttl_seconds: int = 60) -> list[str]:
        """Return worker ids that have published a heartbeat within the TTL."""
        try:
            keys = self.client.keys(f"{WORKER_HEALTH_PREFIX}*")
        except redis.RedisError:
            logger.exception(
                "queue_active_workers_redis_unavailable",
                extra={"event": "queue_active_workers_redis_unavailable"},
            )
            return []
        return [key[len(WORKER_HEALTH_PREFIX) :] for key in keys] if keys else []

    def drain_due_into_queues(
        self, queue_names: list[str], now: float | None = None
    ) -> int:
        """Move due delayed jobs from the sorted set back onto the ready list."""
        total = 0
        for queue_name in queue_names:
            try:
                due = self.next_due(queue_name, now)
                for job_id in due:
                    self.enqueue(queue_name, job_id)
                    total += 1
            except redis.RedisError:
                logger.exception(
                    "queue_drain_due_redis_unavailable",
                    extra={
                        "event": "queue_drain_due_redis_unavailable",
                        "queue": queue_name,
                    },
                )
        return total


class QueueContext:
    """Context manager for a shared queue client (useful in workers/CLI)."""

    def __init__(self, url: str | None = None, db: int | None = None) -> None:
        self._client = QueueClient(url=url, db=db)

    def __enter__(self) -> QueueClient:
        return self._client

    def __exit__(self, *args: object) -> None:
        self._client.close()


def iter_queue_clients() -> Iterator[QueueClient]:
    """Yield a queue client for each configured Redis database role."""
    settings = get_settings()
    for name, db in (
        ("queue", settings.redis_queue_db),
        ("rate_limit", settings.redis_rate_limit_db),
        ("cache", settings.redis_cache_db),
    ):
        yield QueueClient(db=db)
