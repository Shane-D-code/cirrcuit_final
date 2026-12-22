from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.ingestion.models.document import IndustrialDocument
    from app.modules.ingestion.models.event import DocumentProcessingEvent
    from app.modules.ingestion.models.extraction import JobStage


class IngestionJobType(StrEnum):
    INGESTION = "INGESTION"


class IngestionJobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    RETRY_WAIT = "RETRY_WAIT"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    CANCELLED = "CANCELLED"


ALLOWED_JOB_TRANSITIONS: dict[IngestionJobStatus, frozenset[IngestionJobStatus]] = {
    IngestionJobStatus.QUEUED: frozenset(
        {IngestionJobStatus.RUNNING, IngestionJobStatus.CANCELLED}
    ),
    IngestionJobStatus.RUNNING: frozenset(
        {
            IngestionJobStatus.COMPLETED,
            IngestionJobStatus.PARTIAL,
            IngestionJobStatus.FAILED,
            IngestionJobStatus.RETRY_WAIT,
            IngestionJobStatus.CANCEL_REQUESTED,
        }
    ),
    IngestionJobStatus.RETRY_WAIT: frozenset(
        {IngestionJobStatus.RUNNING, IngestionJobStatus.CANCELLED}
    ),
    # A failed job may be requeued for a bounded retry attempt only.
    IngestionJobStatus.FAILED: frozenset(
        {IngestionJobStatus.QUEUED, IngestionJobStatus.RETRY_WAIT}
    ),
    IngestionJobStatus.CANCEL_REQUESTED: frozenset({IngestionJobStatus.CANCELLED}),
    IngestionJobStatus.COMPLETED: frozenset(),
    IngestionJobStatus.PARTIAL: frozenset(),
    IngestionJobStatus.CANCELLED: frozenset(),
}


class InvalidJobTransitionError(ValueError):
    def __init__(self, current: IngestionJobStatus, target: IngestionJobStatus) -> None:
        super().__init__(
            f"Invalid ingestion job transition: {current.value} -> {target.value}"
        )
        self.current = current
        self.target = target


def validate_job_transition(
    current: IngestionJobStatus, target: IngestionJobStatus
) -> None:
    if target not in ALLOWED_JOB_TRANSITIONS[current]:
        raise InvalidJobTransitionError(current, target)


def _enum_values(enum_class: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_class]


class IngestionJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ingestion_jobs"
    __table_args__ = (
        CheckConstraint(
            "progress_percentage >= 0 AND progress_percentage <= 100",
            name="progress_range",
        ),
        CheckConstraint("attempt_count >= 0", name="attempt_count_non_negative"),
        CheckConstraint("max_attempts >= 1", name="max_attempts_positive"),
        Index("ix_ingestion_jobs_organisation_id", "organisation_id"),
        Index("ix_ingestion_jobs_document_id", "document_id"),
        Index("ix_ingestion_jobs_status", "status"),
        Index("ix_ingestion_jobs_org_status", "organisation_id", "status"),
        Index("ix_ingestion_jobs_created_at", "created_at"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_type: Mapped[IngestionJobType] = mapped_column(
        Enum(
            IngestionJobType,
            name="ingestion_job_type",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=IngestionJobType.INGESTION,
        server_default=text("'INGESTION'::ingestion_job_type"),
    )
    status: Mapped[IngestionJobStatus] = mapped_column(
        Enum(
            IngestionJobStatus,
            name="ingestion_job_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=IngestionJobStatus.QUEUED,
        server_default=text("'QUEUED'::ingestion_job_status"),
    )
    progress_percentage: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    current_stage: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attempt_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    max_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=3, server_default=text("3")
    )
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Retry and cancellation tracking for reliable orchestration.
    retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    next_retry_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancellation_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_classification: Mapped[str | None] = mapped_column(String(32), nullable=True)

    document: Mapped[IndustrialDocument] = relationship(back_populates="jobs")
    events: Mapped[list[DocumentProcessingEvent]] = relationship(
        back_populates="job",
        passive_deletes=True,
    )
    stages: Mapped[list[JobStage]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="JobStage.created_at",
    )
