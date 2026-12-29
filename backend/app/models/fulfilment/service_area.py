"""Phase 6: Transporter service areas (Module A).

A service area defines the geographic region in which a transporter operates,
stored as a PostGIS ``geography(Polygon,4326)`` so the platform can test
whether a pickup/delivery facility lies within the transporter's coverage.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.geography import GeographyPolygon

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.transporter import Transporter


class ServiceArea(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A geographic service area covered by a transporter."""

    __tablename__ = "service_areas"
    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0", name="ck_service_areas_name_not_blank"
        ),
        Index("ix_service_areas_transporter_id", "transporter_id"),
        Index(
            "ix_service_areas_boundary_geography",
            "boundary_geography",
            postgresql_using="gist",
        ),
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
    boundary_geography: Mapped[object | None] = mapped_column(
        GeographyPolygon(),
        nullable=True,
        comment="PostGIS geography(Polygon,4326) defining the service area boundary.",
    )
    countries: Mapped[list[str] | None] = mapped_column(
        ARRAY(String(2)), nullable=True, comment="ISO-3166 alpha-2 country codes."
    )
    states: Mapped[list[str] | None] = mapped_column(ARRAY(String(100)), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        default=True,
        server_default=true(),
        nullable=False,
    )

    transporter: Mapped[Transporter] = relationship(back_populates="service_areas")

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ServiceArea {self.id} name={self.name} transporter={self.transporter_id}>"


__all__ = ["ServiceArea"]
