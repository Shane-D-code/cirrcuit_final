"""Repository for queued_jobs (Module A — Background Workers).

PostgreSQL is the source of truth for business job state. Redis is only the
dispatch queue. All data access here uses explicit tenant scoping
(organisation_id) and row locking so multiple worker instances can claim jobs
safely without double-processing.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.queued_job import (
    TERMINAL_STATUSES,
    QueuedJob,
    QueuedJobStatus,
    is_allowed_job_transition,
)

DEFAULT_QUEUE = "default"


class QueuedJobRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    # -- write ----------------------------------------------------------------

    def add(
        self,
        *,
        queue_name: str,
        job_type: str,
        payload: dict[str, Any],
        organisation_id: UUID,
        max_attempts: int | None = None,
        next_run_at: datetime | None = None,
    ) -> QueuedJob:
        from app.core.config import get_settings as _gs

        settings = _gs()
        job = QueuedJob(
            queue_name=queue_name,
            job_type=job_type,
            payload=payload,
            status=QueuedJobStatus.PENDING,
            attempt_count=0,
            max_attempts=max_attempts
            if max_attempts is not None
            else settings.job_default_max_attempts,
            next_run_at=next_run_at if next_run_at is not None else datetime.now(UTC),
            organisation_id=organisation_id,
        )
        self._session.add(job)
        self._session.flush()
        return job

    def get_by_id(self, job_id: UUID) -> QueuedJob | None:
        return self._session.get(QueuedJob, job_id)

    def get_for_update(self, job_id: UUID) -> QueuedJob | None:
        """Lock a job row for claim/complete/fail (SELECT FOR UPDATE)."""
        stmt = (
            select(QueuedJob)
            .where(QueuedJob.id == job_id)
            .with_for_update(of=QueuedJob, skip_locked=False)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def list_pending_due(
        self,
        *,
        organisation_id: UUID | None = None,
        queue_name: str | None = None,
        limit: int = 50,
    ) -> list[QueuedJob]:
        """List PENDING jobs whose next_run_at has passed (for the poller)."""
        stmt = select(QueuedJob).where(
            QueuedJob.status == QueuedJobStatus.PENDING,
            QueuedJob.next_run_at <= datetime.now(UTC),
        )
        if organisation_id is not None:
            stmt = stmt.where(QueuedJob.organisation_id == organisation_id)
        if queue_name is not None:
            stmt = stmt.where(QueuedJob.queue_name == queue_name)
        stmt = stmt.order_by(QueuedJob.next_run_at.asc()).limit(limit)
        return list(self._session.execute(stmt).scalars())

    def list_for_organisation(
        self,
        organisation_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        job_type: str | None = None,
        queue_name: str | None = None,
    ) -> tuple[list[QueuedJob], int]:
        """Paginated, tenant-scoped listing."""

        base = select(QueuedJob).where(QueuedJob.organisation_id == organisation_id)
        count_base = (
            select(func.count())
            .select_from(QueuedJob)
            .where(QueuedJob.organisation_id == organisation_id)
        )
        if status is not None:
            base = base.where(QueuedJob.status == status)
            count_base = count_base.where(QueuedJob.status == status)
        if job_type is not None:
            base = base.where(QueuedJob.job_type == job_type)
            count_base = count_base.where(QueuedJob.job_type == job_type)
        if queue_name is not None:
            base = base.where(QueuedJob.queue_name == queue_name)
            count_base = count_base.where(QueuedJob.queue_name == queue_name)

        total = self._session.execute(count_base).scalar_one()
        base = base.order_by(QueuedJob.created_at.desc())
        offset = (page - 1) * page_size
        base = base.offset(offset).limit(page_size)
        jobs = list(self._session.execute(base).scalars())
        return jobs, int(total)

    # -- lifecycle transitions -----------------------------------------------

    def claim(self, job_id: UUID) -> QueuedJob | None:
        """Transition PENDING -> CLAIMED if the job is due and not locked."""
        job = self.get_for_update(job_id)
        if job is None:
            return None
        if job.status != QueuedJobStatus.PENDING or not job.is_expired:
            self._session.rollback()
            return None
        if not is_allowed_job_transition(job.status_enum, QueuedJobStatus.CLAIMED):
            self._session.rollback()
            return None
        job.status = QueuedJobStatus.CLAIMED
        job.claimed_at = datetime.now(UTC)
        self._session.flush()
        return job

    def start(self, job_id: UUID) -> QueuedJob | None:
        """Transition CLAIMED -> RUNNING."""
        job = self.get_for_update(job_id)
        if job is None or job.status != QueuedJobStatus.CLAIMED:
            self._session.rollback()
            return None
        job.status = QueuedJobStatus.RUNNING
        job.started_at = datetime.now(UTC)
        self._session.flush()
        return job

    def complete(self, job_id: UUID, duration_ms: int | None = None) -> QueuedJob:
        job = self.get_for_update(job_id)
        if job is None:
            raise ValueError(f"queued_job {job_id} not found")
        job.status = QueuedJobStatus.COMPLETED
        job.completed_at = datetime.now(UTC)
        job.duration_ms = duration_ms
        self._session.flush()
        return job

    def fail(
        self,
        job_id: UUID,
        *,
        error_code: str,
        error_message: str,
        duration_ms: int | None = None,
    ) -> QueuedJob:
        """Mark FAILED. Caller decides whether to requeue for retry."""
        job = self.get_for_update(job_id)
        if job is None:
            raise ValueError(f"queued_job {job_id} not found")
        job.status = QueuedJobStatus.FAILED
        job.completed_at = datetime.now(UTC)
        job.duration_ms = duration_ms
        job.error_code = error_code
        job.error_message = error_message
        self._session.flush()
        return job

    def requeue_for_retry(
        self,
        job_id: UUID,
        *,
        next_run_at: datetime,
    ) -> QueuedJob | None:
        """Move a failed job back to PENDING with a backoff-scheduled run time."""
        job = self.get_for_update(job_id)
        if job is None or job.status != QueuedJobStatus.FAILED:
            self._session.rollback()
            return None
        job.status = QueuedJobStatus.PENDING
        job.next_run_at = next_run_at
        job.completed_at = None
        job.error_code = None
        job.error_message = None
        job.attempt_count += 1
        self._session.flush()
        return job

    def cancel(self, job_id: UUID) -> QueuedJob | None:
        """Cancel a PENDING/CLAIMED job (not yet terminal)."""
        job = self.get_for_update(job_id)
        if job is None:
            return None
        if job.status in TERMINAL_STATUSES:
            self._session.rollback()
            return None
        job.status = QueuedJobStatus.CANCELLED
        job.cancelled_at = datetime.now(UTC)
        job.completed_at = datetime.now(UTC)
        self._session.flush()
        return job

    def move_to_dead_letter(self, job_id: UUID) -> QueuedJob | None:
        """Promote an exhausted failed job to the dead-letter queue."""
        job = self.get_for_update(job_id)
        if job is None or job.status != QueuedJobStatus.FAILED:
            self._session.rollback()
            return None
        job.status = QueuedJobStatus.DEAD_LETTER
        job.completed_at = datetime.now(UTC)
        self._session.flush()
        return job

    # -- recovery -------------------------------------------------------------

    def list_running_stale(self, *, older_than: datetime) -> list[QueuedJob]:
        """RUNNING jobs that have not been updated (crashed workers)."""
        stmt = select(QueuedJob).where(
            QueuedJob.status == QueuedJobStatus.RUNNING,
            QueuedJob.updated_at < older_than,
        )
        return list(self._session.execute(stmt).scalars())
