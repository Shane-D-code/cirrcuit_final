"""Phase 6: Load management model (Module C).

A shipment contains one or more loads. Each load carries its own vehicle,
driver reference, dispatch/delivery timestamps, dispatch and received weights,
weighbridge documentation and proof of delivery. Loads have independent
documentation.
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
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.fulfilment.enums import LoadStatus
from app.models.listing import QuantityUnit

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.shipment import Shipment
    from app.models.fulfilment.vehicle import Vehicle


class Load(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One load within a shipment, with independent documentation."""

    __tablename__ = "loads"
    __table_args__ = (
        CheckConstraint(
            "dispatch_weight IS NULL OR dispatch_weight > 0",
            name="ck_loads_dispatch_weight_positive",
        ),
        CheckConstraint(
            "received_weight IS NULL OR received_weight <= dispatch_weight",
            name="ck_loads_received_weight_not_exceed_dispatch",
        ),
        CheckConstraint(
            "delivered_at IS NULL OR dispatched_at IS NULL OR "
            "delivered_at >= dispatched_at",
            name="ck_loads_delivery_after_dispatch",
        ),
        CheckConstraint(
            "status IN ('DRAFT','DISPATCHED','IN_TRANSIT','DELIVERED',"
            "'RECEIVED','REJECTED','EXCEPTION')",
            name="ck_loads_status",
        ),
        Index("ix_loads_shipment_id", "shipment_id"),
        Index("ix_loads_vehicle_id", "vehicle_id"),
        Index("ix_loads_load_identifier", "load_identifier"),
        Index("ix_loads_status", "status"),
    )

    shipment_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("shipments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Buyer organisation owning the load (tenant scoping).",
    )
    load_identifier: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    vehicle_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    driver_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dispatched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dispatch_weight: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    received_weight: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    quantity_unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="load_quantity_unit",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    weighbridge_document_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    proof_of_delivery_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        Enum(
            LoadStatus,
            name="load_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'DRAFT'::load_status"),
        default=LoadStatus.DRAFT,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    shipment: Mapped[Shipment] = relationship(back_populates="loads")
    vehicle: Mapped[Vehicle] = relationship(back_populates="loads")

    @property
    def status_enum(self) -> LoadStatus:
        return LoadStatus(self.status)

    @property
    def weight_difference(self) -> float | None:
        """Dispatch weight minus received weight (Module E: Weight Difference)."""
        if self.received_weight is None:
            return None
        return float(self.dispatch_weight) - float(self.received_weight)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Load {self.load_identifier} shipment={self.shipment_id} status={self.status}>"


__all__ = ["Load"]
