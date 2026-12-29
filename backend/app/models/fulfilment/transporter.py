"""Phase 6: Transporter management models (Module A).

Transporter profiles are owned by an organisation. An organisation must be
verified before it can activate a transporter profile. Transporter and customer
contact information is role-protected: owning organisation / platform admins see
full contact details; other parties see a public summary only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.service_area import ServiceArea
    from app.models.fulfilment.transporter_permit import TransporterPermit
    from app.models.fulfilment.vehicle import Vehicle
    from app.models.organisation import Organisation


class Transporter(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A transporter profile owned by an organisation.

    ``verification_status`` tracks the organisation's document-based verification
    (DRAFT -> SUBMITTED -> UNDER_REVIEW -> VERIFIED/REJECTED). ``status`` tracks
    the transporter's operational status (PENDING -> VERIFIED -> SUSPENDED/REVOKED).
    A transporter can only be activated (VERIFIED) when its organisation is
    verified.
    """

    __tablename__ = "transporters"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('DRAFT','SUBMITTED','UNDER_REVIEW','VERIFIED','REJECTED','SUSPENDED')",
            name="ck_transporters_verification_status",
        ),
        CheckConstraint(
            "status IN ('PENDING','VERIFIED','SUSPENDED','REVOKED')",
            name="ck_transporters_status",
        ),
        Index("ix_transporters_organisation_id", "organisation_id"),
        Index("ix_transporters_status", "status"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        unique=True,
        comment="Owning organisation (one transporter profile per organisation).",
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'PENDING'::varchar"),
        default="PENDING",
        index=True,
    )
    verification_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'DRAFT'::varchar"),
        default="DRAFT",
        index=True,
    )
    contact_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    contact_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    operating_radius_km: Mapped[float | None] = mapped_column(nullable=True)
    preferred_vehicle_types: Mapped[list[str] | None] = mapped_column(
        ARRAY(String(32)), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )

    organisation: Mapped[Organisation] = relationship()
    permits: Mapped[list[TransporterPermit]] = relationship(
        back_populates="transporter", cascade="all, delete-orphan"
    )
    service_areas: Mapped[list[ServiceArea]] = relationship(
        back_populates="transporter", cascade="all, delete-orphan"
    )
    vehicles: Mapped[list[Vehicle]] = relationship(
        back_populates="transporter", cascade="all, delete-orphan"
    )

    @property
    def is_verified(self) -> bool:
        return self.status == "VERIFIED" and self.verification_status == "VERIFIED"

    @property
    def public_summary(self) -> dict:
        """Public view: never exposes contact or assignment information."""
        return {
            "id": str(self.id),
            "organisation_id": str(self.organisation_id),
            "status": self.status,
            "verification_status": self.verification_status,
            "operating_radius_km": self.operating_radius_km,
            "preferred_vehicle_types": self.preferred_vehicle_types or [],
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<Transporter {self.id} org={self.organisation_id} status={self.status}>"
        )


__all__ = ["Transporter"]
