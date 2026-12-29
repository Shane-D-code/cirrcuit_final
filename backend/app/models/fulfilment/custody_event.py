"""Phase 6: Chain of custody model (Module D).

Append-only custody events with a hash chain for tamper-evidence. Each event's
``current_event_hash`` is computed by the service layer as:

    current_event_hash = sha256(previous_event_hash + canonical_event_payload)

Database triggers reject UPDATE and DELETE on ``custody_events`` so history is
append-only. Corrections are recorded as new events, never by overwriting.

The hash chain provides tamper-evidence of the *record*, not proof that the
physical event actually occurred.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.fulfilment.enums import CustodyEventType


class CustodyEvent(Base, UUIDPrimaryKeyMixin):
    """One append-only custody event in the hash chain."""

    __tablename__ = "custody_events"
    __table_args__ = (
        Index("ix_custody_events_shipment_occurred", "shipment_id", "occurred_at"),
        Index("ix_custody_events_order_occurred", "order_id", "occurred_at"),
        Index("ix_custody_events_event_type", "event_type"),
        Index("ix_custody_events_actor_org", "actor_organisation_id"),
        Index("ix_custody_events_current_hash", "current_event_hash", unique=True),
    )

    order_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    shipment_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("shipments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    load_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("loads.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(
        Enum(
            CustodyEventType,
            name="custody_event_type",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        index=True,
    )
    actor_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    facility_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    location_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    document_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    previous_event_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    current_event_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    @property
    def event_type_enum(self) -> CustodyEventType:
        return CustodyEventType(self.event_type)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<CustodyEvent {self.event_type} at {self.iso_occurred()}>"

    def iso_occurred(self) -> str:
        return self.occurred_at.isoformat() if self.occurred_at else None  # type: ignore[union-attr]


__all__ = ["CustodyEvent"]
