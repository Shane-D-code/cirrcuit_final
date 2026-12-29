"""Transactional outbox event model (Module B).

Outbox events are written in the same database transaction as the business
record they describe. A poller publishes PENDING events to consumers and tracks
delivery status with retries and dead-letter handling.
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


class OutboxEventStatus(StrEnum):
    PENDING = "PENDING"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"
    DEAD_LETTER = "DEAD_LETTER"


TERMINAL_STATUSES = frozenset(
    {
        OutboxEventStatus.PUBLISHED,
        OutboxEventStatus.FAILED,
        OutboxEventStatus.DEAD_LETTER,
    }
)


class OutboxEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One durable event waiting to be published to consumers."""

    __tablename__ = "outbox_events"
    __table_args__ = (
        CheckConstraint(
            "attempts >= 0",
            name="ck_outbox_events_attempts_non_negative",
        ),
        CheckConstraint(
            "max_attempts > 0",
            name="ck_outbox_events_max_attempts_positive",
        ),
        CheckConstraint(
            "status IN ('PENDING','PUBLISHED','FAILED','DEAD_LETTER')",
            name="ck_outbox_events_status_valid",
        ),
        Index("ix_outbox_events_organisation_id", "organisation_id"),
        Index("ix_outbox_events_status", "status"),
        Index("ix_outbox_events_next_attempt", "next_attempt_at"),
        Index("ix_outbox_events_org_status", "organisation_id", "status"),
        Index(
            "ix_outbox_events_pending_due",
            "status",
            "next_attempt_at",
            postgresql_where=text("status = 'PENDING'"),
        ),
        Index(
            "ux_outbox_events_aggregate_event",
            "aggregate_type",
            "aggregate_id",
            "event_type",
            postgresql_where=text("status IN ('PENDING','PUBLISHED')"),
        ),
    )

    aggregate_type: Mapped[str] = mapped_column(String(80), nullable=False)
    aggregate_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    event_payload: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    status: Mapped[str] = mapped_column(
        Enum(
            OutboxEventStatus,
            name="outbox_event_status",
            native_enum=False,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'PENDING'::varchar"),
        default=OutboxEventStatus.PENDING,
        index=True,
    )
    attempts: Mapped[int] = mapped_column(
        nullable=False, server_default=text("0"), default=0
    )
    max_attempts: Mapped[int] = mapped_column(
        nullable=False, server_default=text("5"), default=5
    )
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        default=lambda: datetime.now(UTC),
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    @property
    def status_enum(self) -> OutboxEventStatus:
        return OutboxEventStatus(self.status)

    @property
    def is_terminal(self) -> bool:
        return self.status_enum in TERMINAL_STATUSES

    @property
    def is_due(self) -> bool:
        return (
            self.status_enum == OutboxEventStatus.PENDING
            and datetime.now(UTC) >= self.next_attempt_at
        )
