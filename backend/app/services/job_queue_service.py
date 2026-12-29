"""Job queue service (Module A — Background Workers).

Enqueues durable jobs into PostgreSQL (source of truth) and pushes the job id
onto the Redis dispatch queue. Independent worker processes claim jobs from
Redis, load the row with FOR UPDATE, and execute the registered handler.

Job idempotency is achieved by making handlers idempotent keyed on
``payload["idempotency_key"]`` and by the at-least-once claim/ack contract:
a job id is only removed from Redis once the row is claimed.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from app.core.queue import QueueClient
from app.repositories.queued_job_repository import QueuedJobRepository


class JobQueueService:
    def __init__(self, session, queue: QueueClient | None = None) -> None:
        self._session = session
        self._jobs = QueuedJobRepository(session)
        self._queue = queue or QueueClient()

    # -- enqueue --------------------------------------------------------------

    def enqueue(
        self,
        *,
        queue_name: str = "default",
        job_type: str,
        payload: dict[str, Any],
        organisation_id: UUID,
        max_attempts: int | None = None,
        run_at: datetime | None = None,
    ) -> UUID:
        """Persist a job and push it onto the Redis dispatch queue.

        The row is flushed (within the caller's transaction) before the Redis
        push so the job is durable even if the worker crashes before claiming.
        """
        job = self._jobs.add(
            queue_name=queue_name,
            job_type=job_type,
            payload=payload,
            organisation_id=organisation_id,
            max_attempts=max_attempts,
            next_run_at=run_at,
        )
        self._session.flush()
        self._queue.enqueue(queue_name, job.id)
        return job.id

    def enqueue_delayed(
        self,
        *,
        queue_name: str = "default",
        job_type: str,
        payload: dict[str, Any],
        organisation_id: UUID,
        run_at: datetime,
        max_attempts: int | None = None,
    ) -> UUID:
        """Persist a job scheduled for a future run time (no immediate Redis push)."""
        job = self._jobs.add(
            queue_name=queue_name,
            job_type=job_type,
            payload=payload,
            organisation_id=organisation_id,
            max_attempts=max_attempts,
            next_run_at=run_at,
        )
        self._session.flush()
        self._queue.enqueue_delayed(queue_name, job.id, run_at.timestamp())
        return job.id

    # -- lifecycle ------------------------------------------------------------

    def get(self, job_id: UUID):
        return self._jobs.get_by_id(job_id)

    def cancel(self, job_id: UUID):
        """Request cancellation. PENDING/CLAIMED jobs move to CANCELLED."""
        return self._jobs.cancel(job_id)

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        job_type: str | None = None,
        queue_name: str | None = None,
    ):
        return self._jobs.list_for_organisation(
            organisation_id,
            page=page,
            page_size=page_size,
            status=status,
            job_type=job_type,
            queue_name=queue_name,
        )


# Handler registry ------------------------------------------------------------

JobHandler = Callable[[dict[str, Any]], None]


class JobHandlerRegistry:
    """Maps job_type -> handler function. Handlers must be idempotent."""

    def __init__(self) -> None:
        self._handlers: dict[str, JobHandler] = {}

    def register(self, job_type: str, handler: JobHandler) -> None:
        self._handlers[job_type] = handler

    def get(self, job_type: str) -> JobHandler | None:
        return self._handlers.get(job_type)


handler_registry = JobHandlerRegistry()
