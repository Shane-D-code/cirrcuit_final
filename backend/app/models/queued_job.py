"""Queued job model (Module A — Background Workers).

Durable job state lives in PostgreSQL; Redis is only the dispatch queue. This
table is the source of truth for job status, retry history, cancellation and
processing timeouts.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class QueuedJobStatus(StrEnum):
    PENDING = "PENDING"
    CLAIMED = "CLAIMED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    DEAD_LETTER = "DEAD_LETTER"


TERMINAL_STATUSES = frozenset(
    {
        QueuedJobStatus.COMPLETED,
        QueuedJobStatus.FAILED,
        QueuedJobStatus.CANCELLED,
        QueuedJobStatus.DEAD_LETTER,
    }
)


ALLOWED_JOB_TRANSITIONS: dict[QueuedJobStatus, frozenset[QueuedJobStatus]] = {
    QueuedJobStatus.PENDING: {
        QueuedJobStatus.CLAIMED,
        QueuedJobStatus.CANCELLED,
    },
    QueuedJobStatus.CLAIMED: {
        QueuedJobStatus.RUNNING,
        QueuedJobStatus.CANCELLED,
    },
    QueuedJobStatus.RUNNING: {
        QueuedJobStatus.COMPLETED,
        QueuedJobStatus.FAILED,
        QueuedJobStatus.CANCELLED,
    },
    QueuedJobStatus.COMPLETED: frozenset(),
    QueuedJobStatus.FAILED: {
        QueuedJobStatus.PENDING,  # retry after backoff
        QueuedJobStatus.DEAD_LETTER,
    },
    QueuedJobStatus.CANCELLED: frozenset(),
    QueuedJobStatus.DEAD_LETTER: frozenset(),
}


def is_allowed_job_transition(
    from_status: QueuedJobStatus, to_status: QueuedJobStatus
) -> bool:
    return to_status in ALLOWED_JOB_TRANSITIONS.get(from_status, frozenset())


class QueuedJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One durable unit of background work."""

    __tablename__ = "queued_jobs"
    __table_args__ = (
        CheckConstraint(
            "attempt_count >= 0",
            name="ck_queued_jobs_attempt_count_non_negative",
        ),
        CheckConstraint(
            "max_attempts > 0",
            name="ck_queued_jobs_max_attempts_positive",
        ),
        CheckConstraint(
            "status IN ('PENDING','CLAIMED','RUNNING','COMPLETED','FAILED','CANCELLED','DEAD_LETTER')",
            name="ck_queued_jobs_status_valid",
        ),
        Index("ix_queued_jobs_organisation_id", "organisation_id"),
        Index("ix_queued_jobs_queue_status", "queue_name", "status"),
        Index("ix_queued_jobs_next_run_at", "next_run_at"),
        Index("ix_queued_jobs_status", "status"),
        Index("ix_queued_jobs_org_status", "organisation_id", "status"),
    )

    queue_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    job_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    status: Mapped[str] = mapped_column(
        Enum(
            QueuedJobStatus,
            name="queued_job_status",
            native_enum=False,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'PENDING'::varchar"),
        default=QueuedJobStatus.PENDING,
        index=True,
    )
    attempt_count: Mapped[int] = mapped_column(
        nullable=False, server_default=text("0"), default=0
    )
    max_attempts: Mapped[int] = mapped_column(
        nullable=False, server_default=text("3"), default=3
    )
    next_run_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        default=lambda: datetime.now(UTC),
    )
    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    @property
    def status_enum(self) -> QueuedJobStatus:
        return QueuedJobStatus(self.status)

    @property
    def is_terminal(self) -> bool:
        return self.status_enum in TERMINAL_STATUSES

    @property
    def is_expired(self) -> bool:
        """True if next_run_at has passed (used by the poller to pick due jobs)."""
        return datetime.now(UTC) >= self.next_run_at
