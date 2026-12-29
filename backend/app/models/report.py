"""Assessment report model.

Reports are generated from actual suitability assessment records and preserve
the exact inputs and rule versions used, so a historical report remains
reproducible even after observations, standards or requirements change.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.industrial_application import (
        IndustrialApplication,
        MaterialApplicationSuitability,
    )
    from app.models.material_profile import MaterialProfile
    from app.models.organisation import Organisation
    from app.models.user import User


# Report statuses, kept as plain strings to avoid a new Postgres enum type.
REPORT_STATUSES = ("PENDING", "GENERATED", "FAILED")


class AssessmentReport(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A generated assessment report, stored for reproducible retrieval."""

    __tablename__ = "assessment_reports"

    material_profile_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_applications.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    suitability_assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_application_suitability.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    report_version: Mapped[int] = mapped_column(
        nullable=False, server_default=text("1")
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'PENDING'")
    )
    # Storage key for the generated PDF (relative to the document storage root).
    storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Exact assessment inputs and rule versions at generation time, for
    # reproducibility (Phase 6 / Requirement 9.4).
    input_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    generated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    material_profile: Mapped[MaterialProfile] = relationship()
    application: Mapped[IndustrialApplication] = relationship()
    suitability_assessment: Mapped[MaterialApplicationSuitability | None] = (
        relationship()
    )
    organisation: Mapped[Organisation | None] = relationship()
    generated_by: Mapped[User | None] = relationship()


# Assessment snapshots capture a point-in-time copy of an assessment so that
# historical results remain reproducible when observations, standards or
# requirements change.
class AssessmentSnapshot(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An immutable snapshot of a suitability assessment at a point in time."""

    __tablename__ = "assessment_snapshots"

    suitability_assessment_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_application_suitability.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    snapshot_name: Mapped[str] = mapped_column(String(255), nullable=False)
    snapshot_version: Mapped[int] = mapped_column(
        nullable=False, server_default=text("1")
    )
    # Full point-in-time capture of the assessment and its requirement
    # assessments, including observation values, standards clauses, and
    # comparability results. Preserved as JSON so it never changes even if
    # the underlying observations or standards are updated.
    snapshot_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    suitability_assessment: Mapped[MaterialApplicationSuitability] = relationship()
    organisation: Mapped[Organisation | None] = relationship()
    created_by: Mapped[User | None] = relationship()
