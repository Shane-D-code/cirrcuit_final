"""Phase 6: Environmental impact model (Module I).

Records actual accepted material quantities and distinguishes:

- actual accepted material quantity (from a validated buyer receipt),
- estimated diversion,
- modelled emissions impact, and
- verified emissions reduction.

An emissions reduction is only recorded when backed by a defensible baseline and
a validated methodology (``methodology_validated = true`` plus a non-blank
``baseline_reference``). The platform never claims an emissions reduction
without that basis.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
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

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.load import Load
    from app.models.fulfilment.shipment import Shipment


class EnvironmentalImpact(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Environmental impact record for a shipment or load.

    ``accepted_quantity`` is the actual accepted material quantity (from a
    validated buyer receipt). ``modelled_emissions_impact`` and
    ``verified_emissions_reduction`` are only meaningful when
    ``methodology_validated`` is true and a ``baseline_reference`` is present.
    """

    __tablename__ = "environmental_impacts"
    __table_args__ = (
        CheckConstraint(
            "accepted_quantity >= 0",
            name="ck_environmental_impacts_accepted_quantity_non_negative",
        ),
        CheckConstraint(
            "estimated_diversion >= 0",
            name="ck_environmental_impacts_estimated_diversion_non_negative",
        ),
        CheckConstraint(
            "modelled_emissions_impact >= 0",
            name="ck_environmental_impacts_modelled_emissions_non_negative",
        ),
        CheckConstraint(
            "verified_emissions_reduction IS NULL OR verified_emissions_reduction >= 0",
            name="ck_environmental_impacts_verified_reduction_non_negative",
        ),
        # A verified emissions reduction requires a defensible baseline and a
        # validated methodology — never claim a reduction without this basis.
        CheckConstraint(
            "verified_emissions_reduction IS NULL OR "
            "(methodology_validated = true AND length(trim(baseline_reference)) > 0)",
            name="ck_environmental_impacts_reduction_requires_baseline",
        ),
        Index("ix_environmental_impacts_shipment_id", "shipment_id"),
        Index("ix_environmental_impacts_load_id", "load_id"),
        Index("ix_environmental_impacts_created_at", "created_at"),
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
    accepted_quantity: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    estimated_diversion: Mapped[float] = mapped_column(
        Numeric(20, 4),
        nullable=False,
        server_default=text("0"),
        default=0.0,
    )
    modelled_emissions_impact: Mapped[float | None] = mapped_column(
        Numeric(20, 4), nullable=True
    )
    verified_emissions_reduction: Mapped[float | None] = mapped_column(
        Numeric(20, 4), nullable=True
    )
    methodology_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    methodology_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    methodology_validated: Mapped[bool] = mapped_column(
        nullable=False,
        server_default=text("false"),
        default=False,
    )
    baseline_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    unit: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'kg CO2e'"),
        default="kg CO2e",
    )

    shipment: Mapped[Shipment | None] = relationship()
    load: Mapped[Load | None] = relationship()

    @property
    def impact_summary(self) -> dict:
        return {
            "accepted_quantity": float(self.accepted_quantity),
            "estimated_diversion": float(self.estimated_diversion),
            "modelled_emissions_impact": (
                float(self.modelled_emissions_impact)
                if self.modelled_emissions_impact is not None
                else None
            ),
            "verified_emissions_reduction": (
                float(self.verified_emissions_reduction)
                if self.verified_emissions_reduction is not None
                else None
            ),
            "methodology_validated": self.methodology_validated,
            "unit": self.unit,
        }

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<EnvironmentalImpact {self.id} accepted_qty={self.accepted_quantity} unit={self.unit}>"


__all__ = ["EnvironmentalImpact"]
