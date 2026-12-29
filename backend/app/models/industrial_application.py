"""Batch 03 Prompt 03 models: industrial applications, requirements, and suitability assessments.

These models connect CIRCUIT's material ontology and scientific material intelligence
to potential industrial applications through evidence-based suitability assessment.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.models.standard import StandardClause

if TYPE_CHECKING:
    from app.models.application_requirement_version import ApplicationRequirementVersion
    from app.models.material_profile import MaterialProfile
    from app.models.material_property_observation import MaterialPropertyObservation
    from app.models.property_definition import PropertyDefinition
    from app.models.user import User


class IndustrialApplication(Base, UUIDPrimaryKeyMixin):
    """A possible industrial application of a material.

    Applications are possible use categories (cement production, concrete,
    aggregate, road construction, bricks, mineral recovery, etc.), not
    declarations of eligibility. They can be GLOBAL (shared reference) or
    ORGANISATION-scoped (specific to one organisation's context).
    """

    __tablename__ = "industrial_applications"

    application_code: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    preferred_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    industrial_sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    scope: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'ORGANISATION'")
    )
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=text("true"))
    ontology_version: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'1.0'")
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
    requirements: Mapped[list[ApplicationRequirement]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )
    suitability_assessments: Mapped[list[MaterialApplicationSuitability]] = (
        relationship(
            back_populates="application",
            cascade="all, delete-orphan",
        )
    )

    @property
    def is_global(self) -> bool:
        return self.scope == "GLOBAL"

    @property
    def is_organisation_scoped(self) -> bool:
        return self.scope == "ORGANISATION"


class ApplicationRequirement(Base, UUIDPrimaryKeyMixin):
    """A technical requirement relevant to an industrial application.

    Requirements describe the properties, characteristics, tests and
    conditions relevant to an application (chemical composition, particle
    size, moisture, density, strength, leachability, contaminant
    concentration, physical stability, functional performance).
    """

    __tablename__ = "application_requirements"

    application_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "industrial_applications.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    requirement_code: Mapped[str] = mapped_column(String(64), nullable=False)
    preferred_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirement_type: Mapped[str] = mapped_column(String(64), nullable=False)
    property_definition_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_property_definitions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    required_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    min_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_mandatory: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("true")
    )
    test_method: Mapped[str | None] = mapped_column(String(255), nullable=True)
    test_standard: Mapped[str | None] = mapped_column(String(255), nullable=True)
    measurement_basis: Mapped[str | None] = mapped_column(String(50), nullable=True)
    conditions_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Optional link to a governed standard clause. When set, the requirement is
    # traceable to standard -> edition -> clause. Optional so existing
    # requirements without a standards source remain valid. Added by migration
    # 0009_standards_intelligence.
    standard_clause_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("standard_clauses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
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
    application: Mapped[IndustrialApplication] = relationship(
        back_populates="requirements",
        foreign_keys=[application_id],
    )
    property_definition: Mapped[PropertyDefinition | None] = relationship()
    standard_clause: Mapped[StandardClause | None] = relationship()
    assessments: Mapped[list[ApplicationRequirementAssessment]] = relationship(
        back_populates="requirement",
        cascade="all, delete-orphan",
    )
    versions: Mapped[list[ApplicationRequirementVersion]] = relationship(
        back_populates="requirement",
        cascade="all, delete-orphan",
        order_by="ApplicationRequirementVersion.version_number",
    )


class MaterialApplicationSuitability(Base, UUIDPrimaryKeyMixin):
    """Overall evidence-based suitability assessment linking a material profile
    to an industrial application.

    Each assessment evaluates whether the available material evidence
    satisfies the application's technical requirements, with per-requirement
    outcomes, comparability grades, rationales, and disclosure of missing
    or uncertain evidence.
    """

    __tablename__ = "material_application_suitability"

    material_profile_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_profiles.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "industrial_applications.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    assessment_status: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'DRAFT'")
    )
    overall_outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    further_testing_required: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    assessed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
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
    material_profile: Mapped[MaterialProfile] = relationship(
        foreign_keys=[material_profile_id],
    )
    application: Mapped[IndustrialApplication] = relationship(
        back_populates="suitability_assessments",
        foreign_keys=[application_id],
    )
    assessed_by: Mapped[User | None] = relationship(
        foreign_keys=[assessed_by_user_id],
    )
    requirement_assessments: Mapped[list[ApplicationRequirementAssessment]] = (
        relationship(
            back_populates="suitability",
            cascade="all, delete-orphan",
        )
    )


class ApplicationRequirementAssessment(Base, UUIDPrimaryKeyMixin):
    """Per-requirement assessment outcome within a material-application
    suitability assessment.

    Captures whether a specific requirement is satisfied by the available
    evidence, the comparability grade between the material evidence and the
    required conditions, the observation and evidence used, the rationale,
    uncertainty notes, and any further testing required.
    """

    __tablename__ = "application_requirement_assessments"

    suitability_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_application_suitability.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "application_requirements.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )
    outcome: Mapped[str] = mapped_column(String(64), nullable=False)
    comparability_grade: Mapped[str | None] = mapped_column(String(64), nullable=True)
    observation_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_property_observations.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    evidence_record_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "evidence_records.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    measured_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    measured_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    conversion_factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    conditions_match: Mapped[bool | None] = mapped_column(nullable=True)
    conditions_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    uncertainty_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    further_testing_required: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_status: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'UNREVIEWED'")
    )
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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
    suitability: Mapped[MaterialApplicationSuitability] = relationship(
        back_populates="requirement_assessments",
        foreign_keys=[suitability_id],
    )
    requirement: Mapped[ApplicationRequirement] = relationship(
        back_populates="assessments",
        foreign_keys=[requirement_id],
    )
    observation: Mapped[MaterialPropertyObservation | None] = relationship(
        foreign_keys=[observation_id],
    )
    reviewed_by: Mapped[User | None] = relationship(
        foreign_keys=[reviewed_by_user_id],
    )
