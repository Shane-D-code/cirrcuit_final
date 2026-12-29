"""Organisation compliance profile model.

An organisation-level compliance profile that references applicable
obligations, evidence and previous assessments. Organisation-level and
facility-level information is kept in separate tables.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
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
    from app.modules.policy.models.jurisdiction import Jurisdiction


class OrganisationComplianceProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A compliance profile for an organisation."""

    __tablename__ = "organisation_compliance_profiles"
    __table_args__ = (
        CheckConstraint(
            "length(trim(profile_id)) > 0",
            name="ck_organisation_compliance_profiles_profile_id_not_blank",
        ),
        Index("ix_organisation_compliance_profiles_organisation_id", "organisation_id"),
        Index("ix_organisation_compliance_profiles_profile_id", "profile_id"),
        Index(
            "ix_organisation_compliance_profiles_jurisdiction",
            "geographic_jurisdiction_id",
        ),
        Index(
            "uq_organisation_compliance_profiles_profile_id_org",
            "profile_id",
            "organisation_id",
            unique=True,
        ),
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

    organisation: Mapped[Organisation] = relationship()
    geographic_jurisdiction: Mapped[Jurisdiction | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<OrganisationComplianceProfile {self.profile_id} org={self.organisation_id}>"
