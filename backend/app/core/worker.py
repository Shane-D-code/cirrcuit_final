"""Background worker core (Module A — Background Workers).

An independent worker process that:
- Claims durable jobs from Redis-backed queues
- Runs handlers with a configurable processing timeout
- Applies retry policies with exponential backoff
- Moves exhausted jobs to the dead-letter queue
- Supports job cancellation
- Publishes health heartbeats for worker-health monitoring

Run with::

    python worker.py

PostgreSQL is the source of truth for job state; Redis is only the dispatch
queue. A worker that crashes mid-processing leaves the row in RUNNING state so
startup recovery (or another worker) can reclaim it.
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.queue import QueueClient
from app.db.session import SessionLocal, dispose_engine
from app.db.tenant import (
    clear_tenant_context,
    set_tenant_context,
    set_worker_tenant_org_id,
)
from app.models.queued_job import (
    QueuedJobStatus,
)
from app.repositories.queued_job_repository import QueuedJobRepository
from app.services.job_queue_service import handler_registry

logger = logging.getLogger("circuit.worker")

_DEFAULT_HANDLERS_REGISTERED = False


def register_default_handlers() -> None:
    """Register built-in job handlers once per process (idempotent)."""
    global _DEFAULT_HANDLERS_REGISTERED
    if _DEFAULT_HANDLERS_REGISTERED:
        return
    from app.modules.ingestion.workers.processor import register_ingestion_handler

    register_ingestion_handler()
    from app.modules.ml_intelligence.services.document_extraction_service import (
        register_extraction_handler,
    )

    register_extraction_handler()
    from app.modules.ml_intelligence.services.family_classifier import (
        register_classification_handler,
    )

    register_classification_handler()
    _DEFAULT_HANDLERS_REGISTERED = True


class JobTimeoutError(TimeoutError):
    """Raised when a job exceeds its processing timeout."""


def _run_with_timeout(
    handler: Callable[[dict[str, Any]], None],
    payload: dict[str, Any],
    timeout_seconds: int,
) -> None:
    """Run a handler synchronously with a hard timeout using SIGALARM.

    SIGALARM only works on the main thread and on Unix, which is the case for
    the worker process. If it is unavailable (e.g. Windows), the handler runs
    without a hard timeout (defensive fallback).
    """
    if sys.platform == "win32" or not hasattr(signal, "SIGALRM"):
        handler(payload)
        return

    def _handler(signum, frame):
        raise JobTimeoutError(f"job exceeded {timeout_seconds}s processing timeout")

    previous = signal.signal(signal.SIGALRM, _handler)
    signal.alarm(timeout_seconds)
    try:
        handler(payload)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


class Worker:
    def __init__(
        self,
        *,
        worker_id: str,
        queue_names: list[str] | None = None,
        concurrency: int = 1,
        session_factory: Callable[[], Session] = SessionLocal,
        queue: QueueClient | None = None,
    ) -> None:
        self.worker_id = worker_id
        self.queue_names = queue_names or ["default"]
        self.concurrency = max(1, concurrency)
        self._session_factory = session_factory
        self._queue = queue or QueueClient()
        register_default_handlers()
        self._running = False
        self._jobs_processed = 0
        self._jobs_failed = 0
        self._started_at = datetime.now(UTC)
        self._last_outbox_poll = 0.0

    # -- lifecycle -----------------------------------------------------------

    def start(self) -> None:
        self._running = True
        logger.info(
            "worker_started",
            extra={
                "event": "worker_started",
                "worker_id": self.worker_id,
                "queues": self.queue_names,
                "concurrency": self.concurrency,
            },
        )
        try:
            self._loop()
        except KeyboardInterrupt:
            logger.info(
                "worker_stopping",
                extra={"event": "worker_stopping", "worker_id": self.worker_id},
            )
        finally:
            self.stop()

    def stop(self) -> None:
        self._running = False
        dispose_engine()
        logger.info(
            "worker_stopped",
            extra={
                "event": "worker_stopped",
                "worker_id": self.worker_id,
                "jobs_processed": self._jobs_processed,
                "jobs_failed": self._jobs_failed,
            },
        )

    # -- main loop -----------------------------------------------------------

    def _loop(self) -> None:
        while self._running:
            try:
                # 0. Poll and dispatch due transactional outbox events.
                self._maybe_process_outbox()

                # 1. Move any due delayed jobs back onto the ready list.
                self._queue.drain_due_into_queues(self.queue_names)

                # 2. Claim the next job id from any configured queue (Redis).
                job_id_str = None
                for queue_name in self.queue_names:
                    job_id_str = self._queue.claim(queue_name, block_seconds=2)
                    if job_id_str is not None:
                        break

                # 3. PostgreSQL fallback: if Redis returned nothing, scan the
                #    durable job table for due PENDING jobs. This keeps jobs
                #    processing when Redis is temporarily unavailable.
                if job_id_str is None:
                    due_job_id = self._poll_postgres_due()
                    if due_job_id is not None:
                        # The PostgreSQL fallback has already moved this row
                        # from PENDING to CLAIMED. Do not try to claim it a
                        # second time in _process_job, or it will be stranded.
                        self._process_job(due_job_id, already_claimed=True)
                        continue
                    time.sleep(1)
                    continue

                try:
                    job_uuid = UUID(job_id_str)
                except ValueError:
                    logger.warning(
                        "worker_invalid_job_id",
                        extra={"event": "worker_invalid_job_id", "job_id": job_id_str},
                    )
                    continue

                self._process_job(job_uuid)

            except Exception:
                logger.exception(
                    "worker_loop_error",
                    extra={"event": "worker_loop_error", "worker_id": self.worker_id},
                )
                time.sleep(1)

    def _maybe_process_outbox(self) -> int:
        """Dispatch due outbox events at most once per configured interval."""
        settings = get_settings()
        now = time.monotonic()
        if now - self._last_outbox_poll < settings.outbox_poll_interval_seconds:
            return 0
        self._last_outbox_poll = now
        from app.services.outbox_service import OutboxService

        session = self._session_factory()
        try:
            published = OutboxService(session).process_due()
            session.commit()
            return published
        except Exception:
            session.rollback()
            logger.exception(
                "outbox_poll_error",
                extra={"event": "outbox_poll_error", "worker_id": self.worker_id},
            )
            return 0
        finally:
            set_worker_tenant_org_id(None)
            clear_tenant_context(session)
            session.close()

    def _poll_postgres_due(self) -> UUID | None:
        """Scan PostgreSQL for a due PENDING job to process directly."""
        session = self._session_factory()
        try:
            due_rows = session.execute(
                text(
                    "SELECT id, organisation_id FROM circuit_worker_list_due_jobs(:limit)"
                ),
                {"limit": len(self.queue_names)},
            ).fetchall()
            repo = QueuedJobRepository(session)
            for row in due_rows:
                set_tenant_context(session, row.organisation_id)
                claimed = repo.claim(row.id)
                if claimed is not None:
                    session.commit()
                    return claimed.id
                session.rollback()
            return None
        finally:
            clear_tenant_context(session)
            session.close()

    # -- job processing ------------------------------------------------------

    def _process_job(self, job_id: UUID, *, already_claimed: bool = False) -> None:
        settings = get_settings()
        session = self._session_factory()
        try:
            org_id = session.execute(
                text("SELECT circuit_worker_get_job_org(:job_id)"),
                {"job_id": job_id},
            ).scalar_one_or_none()
            if org_id is None:
                return
            set_tenant_context(session, org_id)

            repo = QueuedJobRepository(session)

            # Redis delivery leaves the durable row PENDING, so this path
            # claims it. The PostgreSQL fallback claims before dispatching
            # here and must resume that CLAIMED row instead.
            job = (
                repo.get_for_update(job_id)
                if already_claimed
                else repo.claim(job_id)
            )
            if job is None:
                # Already claimed/completed/cancelled by another worker.
                return
            if already_claimed and job.status != QueuedJobStatus.CLAIMED:
                session.rollback()
                return

            # Cancellation check before starting.
            if job.status == QueuedJobStatus.CANCELLED:
                return

            job = repo.start(job_id)
            if job is None:
                return

            handler = handler_registry.get(job.job_type)
            if handler is None:
                raise ValueError(f"no handler registered for job_type={job.job_type}")

            payload = dict(job.payload or {})
            payload.setdefault("organisation_id", str(job.organisation_id))
            idempotency_key = payload.get("idempotency_key")

            started = time.perf_counter()
            set_worker_tenant_org_id(job.organisation_id)
            try:
                _run_with_timeout(
                    handler, payload, settings.job_processing_timeout_seconds
                )
                duration_ms = max(0, int((time.perf_counter() - started) * 1000))
                completed = repo.complete(job_id, duration_ms=duration_ms)
                if "result" in payload:
                    completed.payload = payload
                session.commit()
                self._queue.acknowledge(job.queue_name, job_id)
                self._jobs_processed += 1
                logger.info(
                    "job_completed",
                    extra={
                        "event": "job_completed",
                        "job_id": str(job_id),
                        "job_type": job.job_type,
                        "queue": job.queue_name,
                        "duration_ms": duration_ms,
                        "idempotency_key": idempotency_key,
                    },
                )
            except JobTimeoutError as exc:
                self._handle_failure(
                    session, repo, job, "job_timeout", str(exc), started
                )
            except Exception as exc:
                logger.exception(
                    "job_handler_error",
                    extra={
                        "event": "job_handler_error",
                        "job_id": str(job_id),
                        "job_type": job.job_type,
                    },
                )
                self._handle_failure(
                    session, repo, job, "handler_error", str(exc), started
                )
        finally:
            set_worker_tenant_org_id(None)
            clear_tenant_context(session)
            session.close()

    def _handle_failure(
        self,
        session: Session,
        repo: QueuedJobRepository,
        job,
        error_code: str,
        error_message: str,
        started: float,
    ) -> None:
        settings = get_settings()
        duration_ms = max(0, int((time.perf_counter() - started) * 1000))

        job = repo.fail(
            job.id,
            error_code=error_code,
            error_message=error_message,
            duration_ms=duration_ms,
        )
        if job is None:
            session.rollback()
            return

        # Retry with exponential backoff if attempts remain.
        # ``attempt_count`` increments when a retry is scheduled, so this
        # failure is attempt number ``attempt_count + 1``.
        if job.attempt_count + 1 < job.max_attempts:
            next_attempt = job.attempt_count + 1
            backoff = min(
                settings.job_base_backoff_seconds * (2 ** (next_attempt - 1)),
                settings.job_max_backoff_seconds,
            )
            next_run_at = datetime.now(UTC) + timedelta(seconds=backoff)
            requeued = repo.requeue_for_retry(job.id, next_run_at=next_run_at)
            if requeued is not None:
                # Schedule delayed delivery on Redis so the retry runs at next_run_at.
                self._queue.enqueue_delayed(
                    job.queue_name, job.id, next_run_at.timestamp()
                )
                session.commit()
                self._jobs_failed += 1
                logger.warning(
                    "job_requeued",
                    extra={
                        "event": "job_requeued",
                        "job_id": str(job.id),
                        "attempt": next_attempt,
                        "max_attempts": job.max_attempts,
                        "backoff_seconds": backoff,
                        "next_run_at": next_run_at.isoformat(),
                    },
                )
                return

        # Exhausted -> dead-letter queue.
        repo.move_to_dead_letter(job.id)
        session.commit()
        self._jobs_failed += 1
        logger.warning(
            "job_dead_letter",
            extra={
                "event": "job_dead_letter",
                "job_id": str(job.id),
                "job_type": job.job_type,
                "attempt_count": job.attempt_count,
                "error_code": error_code,
            },
        )

    # -- health --------------------------------------------------------------

    def publish_health(self) -> None:
        self._queue.publish_health(self.worker_id)

    @property
    def stats(self) -> dict[str, Any]:
        return {
            "worker_id": self.worker_id,
            "queues": self.queue_names,
            "running": self._running,
            "jobs_processed": self._jobs_processed,
            "jobs_failed": self._jobs_failed,
            "started_at": self._started_at.isoformat(),
        }


def run_worker(*, worker_id: str, queues: list[str], concurrency: int) -> None:
    settings = get_settings()
    logging.basicConfig(
        level=logging.INFO if settings.app_env != "development" else logging.DEBUG,
        format="%(message)s",
    )
    configure_logging("INFO" if settings.app_env != "development" else "DEBUG")
    worker = Worker(
        worker_id=worker_id,
        queue_names=queues,
        concurrency=concurrency,
    )
    worker.start()


def configure_logging(level: str = "INFO") -> None:
    import logging
    import sys

    from app.core.logging import JsonFormatter

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())


def main() -> None:
    parser = argparse.ArgumentParser(description="CIRCUIT background worker")
    parser.add_argument("--worker-id", default="worker-1")
    parser.add_argument("--queue", action="append", default=["default"])
    parser.add_argument("--concurrency", type=int, default=1)
    args = parser.parse_args()
    run_worker(
        worker_id=args.worker_id, queues=args.queue, concurrency=args.concurrency
    )


if __name__ == "__main__":
    main()
