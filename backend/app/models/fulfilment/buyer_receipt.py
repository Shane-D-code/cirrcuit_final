"""Phase 6: Buyer receipt model (Module E).

The buyer records receipt of a delivery (confirm / partial-accept / reject),
reports quantity discrepancies, attaches evidence and gives a rejection reason.
``Weight Difference = Dispatch Weight - Received Weight`` is computed against
configurable tolerance rules. Orders are never silently closed when quantities
differ.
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
    Text,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.fulfilment.enums import ReceiptStatus

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.dispute import Dispute
    from app.models.fulfilment.load import Load
    from app.models.fulfilment.shipment import Shipment
    from app.models.organisation import Organisation


class BuyerReceipt(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """The buyer's receipt decision for a shipment or an individual load."""

    __tablename__ = "buyer_receipts"
    __table_args__ = (
        CheckConstraint(
            "received_quantity >= 0",
            name="ck_buyer_receipts_received_quantity_non_negative",
        ),
        CheckConstraint(
            "dispatch_weight >= 0",
            name="ck_buyer_receipts_dispatch_weight_non_negative",
        ),
        CheckConstraint(
            "tolerance_percent >= 0 AND tolerance_percent <= 100",
            name="ck_buyer_receipts_tolerance_range",
        ),
        Index("ix_buyer_receipts_shipment_id", "shipment_id"),
        Index("ix_buyer_receipts_load_id", "load_id"),
        Index("ix_buyer_receipts_buyer_organisation_id", "buyer_organisation_id"),
        Index("ix_buyer_receipts_status", "receipt_status"),
    )

    shipment_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("shipments.id", ondelete="RESTRICT"),
        nullable=False,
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
    receipt_status: Mapped[str] = mapped_column(
        Enum(
            ReceiptStatus,
            name="buyer_receipt_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    received_quantity: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    dispatch_weight: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    weight_difference: Mapped[float] = mapped_column(
        Numeric(20, 4),
        nullable=False,
        comment="Dispatch Weight - Received Weight (Module E).",
    )
    tolerance_percent: Mapped[float] = mapped_column(
        Numeric(6, 2),
        nullable=False,
        server_default=text("0"),
        default=0.0,
        comment="Configurable tolerance percentage applied to dispatch weight.",
    )
    within_tolerance: Mapped[bool] = mapped_column(
        nullable=False,
        server_default=true(),
        default=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_ids: Mapped[list[UUID]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
        default=list,
        comment="Document references attached as evidence.",
    )
    dispute_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("disputes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    order_kept_open: Mapped[bool] = mapped_column(
        nullable=False,
        server_default=text("true"),
        default=True,
        comment="When true, quantity discrepancies do not silently close the order.",
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    shipment: Mapped[Shipment] = relationship()
    load: Mapped[Load | None] = relationship()
    buyer_organisation: Mapped[Organisation] = relationship()
    dispute: Mapped[Dispute | None] = relationship()

    @property
    def receipt_status_enum(self) -> ReceiptStatus:
        return ReceiptStatus(self.receipt_status)

    @property
    def computed_weight_difference(self) -> float:
        return float(self.dispatch_weight) - float(self.received_quantity)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<BuyerReceipt {self.id} shipment={self.shipment_id} status={self.receipt_status}>"


__all__ = ["BuyerReceipt"]
