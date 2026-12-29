from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.material_property_observation import MaterialPropertyObservation
    from app.models.user import User


class ObservationVersion(Base):
    """Audit trail version for a material property observation.

    When a measurement is corrected or superseded, a new version record
    is created rather than overwriting the previous one. This preserves
    the complete audit trail of all changes to a measurement.

    Each version captures the full state of the observation at that point,
    including raw values, units, conditions, and provenance information.
    """

    __tablename__ = "observation_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    observation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_property_observations.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    raw_value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    numeric_value: Mapped[float | None] = mapped_column(
        Float,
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
    evidence_id: Mapped[uuid.UUID | None] = mapped_column(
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
    review_status: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    confidence_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    correction_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    corrected_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    # Back-reference to the parent observation
    observation: Mapped[MaterialPropertyObservation] = relationship(
        back_populates="versions",
        foreign_keys=[observation_id],
    )
    # Reference to the reviewer who created this version
    reviewer: Mapped[User | None] = relationship(
        foreign_keys=[corrected_by_user_id],
    )
