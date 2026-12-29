"""Phase 6: Dispute model (Module F).

Disputes are creatable with a category and supporting evidence, have
responsible parties, a status, a resolution and resolution notes. Authorised
platform operators review and resolve disputes. Full audit history is retained
via custody events and the audit events table.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.fulfilment.enums import DisputeCategory, DisputeStatus

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.load import Load
    from app.models.fulfilment.shipment import Shipment
    from app.models.organisation import Organisation
    from app.models.quotations import Order
    from app.models.user import User


class Dispute(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A dispute opened against an order, shipment or load."""

    __tablename__ = "disputes"
    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN','IN_REVIEW','RESOLVED','REJECTED','CLOSED')",
            name="ck_disputes_status",
        ),
        Index("ix_disputes_order_id", "order_id"),
        Index("ix_disputes_shipment_id", "shipment_id"),
        Index("ix_disputes_load_id", "load_id"),
        Index("ix_disputes_buyer_organisation_id", "buyer_organisation_id"),
        Index("ix_disputes_transporter_organisation_id", "transporter_organisation_id"),
        Index("ix_disputes_status", "status"),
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
    buyer_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    transporter_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(
        Enum(
            DisputeCategory,
            name="dispute_category",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        Enum(
            DisputeStatus,
            name="dispute_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'OPEN'::dispute_status"),
        default=DisputeStatus.OPEN,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    supporting_evidence_ids: Mapped[list[UUID]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
        default=list,
    )
    responsible_parties: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
        default=list,
        comment="List of {organisation_id, role} responsible parties.",
    )
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    order: Mapped[Order | None] = relationship()
    shipment: Mapped[Shipment | None] = relationship()
    load: Mapped[Load | None] = relationship()
    buyer_organisation: Mapped[Organisation] = relationship(
        foreign_keys="[Dispute.buyer_organisation_id]"
    )
    transporter_organisation: Mapped[Organisation] = relationship(
        foreign_keys="[Dispute.transporter_organisation_id]"
    )
    resolved_by_user: Mapped[User | None] = relationship()

    @property
    def status_enum(self) -> DisputeStatus:
        return DisputeStatus(self.status)

    @property
    def category_enum(self) -> DisputeCategory:
        return DisputeCategory(self.category)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Dispute {self.id} category={self.category} status={self.status}>"


__all__ = ["Dispute"]
