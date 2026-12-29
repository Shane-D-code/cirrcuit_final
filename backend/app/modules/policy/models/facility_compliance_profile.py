"""Facility compliance profile model.

A facility-level compliance profile linked to the existing facilities table,
capturing location, activity, material categories, permits and evidence
validity. Facility-level information is kept separate from organisation-level
information.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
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

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.modules.knowledge_graph.models.facility import Facility
    from app.modules.policy.models.jurisdiction import Jurisdiction


class FacilityComplianceProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A compliance profile for a facility."""

    __tablename__ = "facility_compliance_profiles"
    __table_args__ = (
        CheckConstraint(
            "length(trim(profile_id)) > 0",
            name="ck_facility_compliance_profiles_profile_id_not_blank",
        ),
        Index("ix_facility_compliance_profiles_facility_id", "facility_id"),
        Index("ix_facility_compliance_profiles_organisation_id", "organisation_id"),
        Index("ix_facility_compliance_profiles_profile_id", "profile_id"),
        Index(
            "ix_facility_compliance_profiles_jurisdiction", "geographic_jurisdiction_id"
        ),
        Index(
            "uq_facility_compliance_profiles_profile_id_org",
            "profile_id",
            "organisation_id",
            unique=True,
        ),
        Index(
            "uq_facility_compliance_profiles_facility_id",
            "facility_id",
            unique=True,
        ),
    )

    facility_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    profile_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    geographic_jurisdiction_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jurisdictions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    industrial_activity_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    material_category_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    intended_application_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    applicable_obligation_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    permits: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    capacity_quantity_attributes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    facility: Mapped[Facility] = relationship()
    organisation: Mapped[Organisation] = relationship()
    geographic_jurisdiction: Mapped[Jurisdiction | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<FacilityComplianceProfile {self.profile_id} facility={self.facility_id}>"
        )
