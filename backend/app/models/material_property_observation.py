from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.material_concept import MaterialConcept
    from app.models.material_profile import MaterialProfile
    from app.models.measurement_condition import MeasurementCondition
    from app.models.observation_version import ObservationVersion
    from app.models.property_definition import PropertyDefinition


class MaterialPropertyObservation(Base, TimestampMixin):
    """A first-class scientific observation of a material property.

    This model represents a single, traceable measurement of a material property.
    It is the core entity for preserving evidence-backed scientific observations.

    Key design principles:
    - Raw values are preserved separately from normalised/numeric values
    - Measurement conditions are captured first-class (temperature, pressure, basis, etc.)
    - Full provenance linkage to evidence records, extraction versions, and organisations
    - Observation status tracking (VERIFIED, UNVERIFIED, PENDING_REVIEW, REJECTED, SUPERSEDED)
    - Support for qualitative (text/boolean) and quantitative (numeric) properties
    - Never replaces raw values with normalised values
    """

    __tablename__ = "material_property_observations"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    material_profile_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_profiles.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    material_concept_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_concepts.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    property_definition_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_property_definitions.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    property_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    canonical_property: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    raw_value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    numeric_value: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    text_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    boolean_value: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )
    raw_unit: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    canonical_unit: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )
    normalised_value: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    measurement_basis: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    measurement_method: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    test_standard: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    sample_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    sample_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    measurement_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    source_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    evidence_record_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "evidence_records.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    extraction_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "extraction_versions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "organisations.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    facility_reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    observation_status: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    confidence_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    below_detection: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("false"),
    )
    measurement_condition_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "measurement_conditions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    # For soft deletion / supersession support
    is_superseded: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("false"),
    )
    superseded_by_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "observation_versions.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    # Relationships
    material_profile: Mapped[MaterialProfile] = relationship(
        back_populates="observations",
    )
    material_concept: Mapped[MaterialConcept] = relationship(
        back_populates="observations",
        foreign_keys=[material_concept_id],
    )
    property_definition: Mapped[PropertyDefinition] = relationship(
        back_populates="observations",
        foreign_keys=[property_definition_id],
    )
    measurement_condition: Mapped[MeasurementCondition | None] = relationship(
        foreign_keys=[measurement_condition_id],
        uselist=False,
    )
    versions: Mapped[list[ObservationVersion]] = relationship(
        back_populates="observation",
        foreign_keys="ObservationVersion.observation_id",
        cascade="all, delete-orphan",
    )
    # Note: evidence_record, extraction_version, and superseded_by are stored as
    # explicit foreign-key columns. The linked ORM models (EvidenceRecord,
    # ExtractionVersion) are not part of this model layer, and the superseded
    # observation is resolved via the ObservationVersion audit trail.
