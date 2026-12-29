"""Phase 6: Transporter rate cards (Module A).

Rate cards define pricing (rate per tonne-km, minimum charge, currency) for
origin/destination zones and an effective date window.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Numeric,
    String,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.transporter import Transporter


class RateCard(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A transporter rate card for a lane / zone pair."""

    __tablename__ = "rate_cards"
    __table_args__ = (
        CheckConstraint(
            "rate_per_tonne_km >= 0",
            name="ck_rate_cards_rate_non_negative",
        ),
        CheckConstraint(
            "minimum_charge >= 0",
            name="ck_rate_cards_minimum_charge_non_negative",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="ck_rate_cards_effective_to_after_from",
        ),
        CheckConstraint(
            "length(trim(currency)) = 3", name="ck_rate_cards_currency_iso_3"
        ),
        Index("ix_rate_cards_transporter_id", "transporter_id"),
        Index("ix_rate_cards_origin_zone", "origin_zone"),
        Index("ix_rate_cards_destination_zone", "destination_zone"),
    )

    transporter_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transporters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Owning organisation (denormalised for tenant row-level security).",
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    origin_zone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    destination_zone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    rate_per_tonne_km: Mapped[float] = mapped_column(
        Numeric(20, 4),
        nullable=False,
        server_default=text("0"),
        default=0.0,
    )
    minimum_charge: Mapped[float] = mapped_column(
        Numeric(20, 2),
        nullable=False,
        server_default=text("0"),
        default=0.0,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        server_default=text("'INR'"),
        default="INR",
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        default=True,
        server_default=true(),
        nullable=False,
    )

    transporter: Mapped[Transporter] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RateCard {self.id} {self.origin_zone}->{self.destination_zone} rate={self.rate_per_tonne_km}>"


__all__ = ["RateCard"]
