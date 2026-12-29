"""Phase 6: Shipment management model (Module B).

A shipment belongs to an accepted :class:`app.models.quotations.Order` and groups
one or more :class:`Load`s. It records the commercial parties, facilities,
planned/actual timing, total expected quantity and transport documents.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.fulfilment.enums import ShipmentStatus
from app.models.listing import QuantityUnit

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.load import Load
    from app.models.fulfilment.transporter import Transporter
    from app.models.quotations import Order
    from app.modules.knowledge_graph.models.facility import Facility


class Shipment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A shipment fulfilling an accepted order, potentially across many loads."""

    __tablename__ = "shipments"
    __table_args__ = (
        CheckConstraint(
            "total_expected_quantity > 0",
            name="ck_shipments_total_expected_quantity_positive",
        ),
        CheckConstraint(
            "planned_delivery_at IS NULL OR planned_dispatch_at IS NULL OR "
            "planned_delivery_at >= planned_dispatch_at",
            name="ck_shipments_delivery_after_dispatch",
        ),
        CheckConstraint(
            "status IN ('DRAFT','SCHEDULED','DISPATCHED','IN_TRANSIT','DELIVERED',"
            "'PARTIALLY_DELIVERED','CANCELLED','EXCEPTION')",
            name="ck_shipments_status",
        ),
        Index("ix_shipments_order_id", "order_id"),
        Index("ix_shipments_transporter_id", "transporter_id"),
        Index("ix_shipments_pickup_facility_id", "pickup_facility_id"),
        Index("ix_shipments_delivery_facility_id", "delivery_facility_id"),
        Index("ix_shipments_status", "status"),
        Index("ix_shipments_created_at", "created_at"),
    )

    order_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Accepted commercial order this shipment fulfils.",
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Buyer organisation owning the shipment (tenant scoping).",
    )
    transporter_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transporters.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    pickup_facility_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    delivery_facility_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    pickup_location_reference: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    delivery_location_reference: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    planned_dispatch_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    planned_delivery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dispatched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(
        Enum(
            ShipmentStatus,
            name="shipment_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'DRAFT'::shipment_status"),
        default=ShipmentStatus.DRAFT,
        index=True,
    )
    total_expected_quantity: Mapped[float] = mapped_column(
        Numeric(20, 4), nullable=False
    )
    quantity_unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="shipment_quantity_unit",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    transport_documents: Mapped[list[dict]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
        default=list,
        comment="Transport document references attached to the shipment.",
    )
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    order: Mapped[Order] = relationship()
    transporter: Mapped[Transporter] = relationship()
    pickup_facility: Mapped[Facility] = relationship(
        foreign_keys="[Shipment.pickup_facility_id]"
    )
    delivery_facility: Mapped[Facility] = relationship(
        foreign_keys="[Shipment.delivery_facility_id]"
    )
    loads: Mapped[list[Load]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )

    @property
    def status_enum(self) -> ShipmentStatus:
        return ShipmentStatus(self.status)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Shipment {self.id} order={self.order_id} status={self.status}>"


__all__ = ["Shipment"]
