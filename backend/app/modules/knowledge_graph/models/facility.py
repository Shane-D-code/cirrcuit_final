"""Batch 04: Facility model.

A facility is an industrial site operated by an organisation.  Facility
records are graph nodes (see GraphNode) but keep their own rich domain
attributes so consumers can inspect facility details without traversing the
graph.

Data quality is explicit: every facility carries a data_source so that
user-entered, document-extracted, independently verified and inferred
information are never silently conflated.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.geography import GEOGRAPHY_EXPRESSION, GeographyPoint

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.organisation import Organisation


class Facility(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An industrial facility owned by an organisation."""

    __tablename__ = "facilities"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="ck_facilities_name_not_blank"),
        CheckConstraint(
            "status IN ('ACTIVE','INACTIVE','PROPOSED','UNDER_REVIEW','RETIRED')",
            name="ck_facilities_status",
        ),
        CheckConstraint(
            "verification_status IN ('UNVERIFIED','PENDING','VERIFIED','REJECTED')",
            name="ck_facilities_verification_status",
        ),
        CheckConstraint(
            "data_source IN ('USER_ENTERED','DOCUMENT_EXTRACTED',"
            "'INDEPENDENTLY_VERIFIED','INFERRED')",
            name="ck_facilities_data_source",
        ),
        Index("ix_facilities_organisation", "organisation_id"),
        Index("ix_facilities_status", "status"),
        Index("ix_facilities_type", "facility_type"),
        Index("ix_facilities_sector", "industrial_sector"),
        Index(
            "ix_facilities_location_geography",
            "location_geography",
            postgresql_using="gist",
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    facility_type: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    industrial_sector: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    latitude: Mapped[float | None] = mapped_column(nullable=True)
    longitude: Mapped[float | None] = mapped_column(nullable=True)
    location_geography: Mapped[object | None] = mapped_column(
        GeographyPoint(),
        Computed(GEOGRAPHY_EXPRESSION, persisted=True),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'ACTIVE'")
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'UNVERIFIED'")
    )
    data_source: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'USER_ENTERED'")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    organisation: Mapped[Organisation] = relationship()

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    @property
    def is_verified(self) -> bool:
        return self.verification_status == "VERIFIED"

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Facility {self.name} ({self.status}, {self.verification_status})>"


__all__ = ["Facility"]
