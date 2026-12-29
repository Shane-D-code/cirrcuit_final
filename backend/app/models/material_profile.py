from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.material_concept import MaterialConcept
    from app.models.material_property_observation import MaterialPropertyObservation
    from app.models.organisation import Organisation


class MaterialProfile(Base, UUIDPrimaryKeyMixin):
    """A structured scientific material profile linked to a canonical MaterialConcept.

    A material profile is a traceable scientific representation of a particular material,
    observed under particular conditions, supported by identifiable evidence and explicit
    uncertainty. Profiles distinguish between different scopes and types of information.

    Profile types:
    - GLOBAL_REFERENCE: Global reference profile, not tied to a specific facility
    - ORGANISATION: Profile specific to an organisation's materials
    - FACILITY: Profile specific to a facility's material characteristics
    - BATCH: Profile representing material from a specific batch/lot
    - HISTORICAL: Profile representing historical material data

    Important distinctions:
    - A global reference profile must not be treated as a measured profile of a specific facility.
    - An organisation's profile must not expose confidential observations to another organisation.
    - A batch profile must retain its batch identity and measurement period.
    """

    __tablename__ = "material_profiles"

    __table_args__ = (
        CheckConstraint(
            "length(trim(profile_name)) > 0",
            name="ck_material_profiles_profile_name_not_blank",
        ),
    )
    material_concept_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_concepts.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "organisations.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )
    profile_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    profile_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    geographic_scope: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    industrial_sector: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    facility_reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    source_classification: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    profile_status: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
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

    # Relationships
    material_concept: Mapped[MaterialConcept] = relationship(
        back_populates="profiles",
        foreign_keys=[material_concept_id],
    )
    organisation: Mapped[Organisation | None] = relationship()
    observations: Mapped[list[MaterialPropertyObservation]] = relationship(
        back_populates="material_profile",
        cascade="all, delete-orphan",
    )

    # Profile type validation
    @property
    def is_global_reference(self) -> bool:
        return self.profile_type == "GLOBAL_REFERENCE"

    @property
    def is_organisation_profile(self) -> bool:
        return self.profile_type == "ORGANISATION"

    @property
    def is_facility_profile(self) -> bool:
        return self.profile_type == "FACILITY"

    @property
    def is_batch_profile(self) -> bool:
        return self.profile_type == "BATCH"

    @property
    def is_historical_profile(self) -> bool:
        return self.profile_type == "HISTORICAL"
