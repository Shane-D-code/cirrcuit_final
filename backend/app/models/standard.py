"""Standards intelligence models.

Governed, traceable standards and clauses that back application requirements and
suitability assessments. Every requirement used in an assessment is traceable to
its source standard and clause; nothing is inferred or fabricated.

Design principles:
- A ``Standard`` is the normative document (e.g. ``ASTM C618``).
- A ``StandardEdition`` is a published edition of a standard with effective and
  withdrawal dates; editions support supersession so historical assessments
  remain reproducible when a standard changes.
- A ``StandardClause`` is a single clause/subclause within an edition, carrying
  the structured requirement (property, unit, min/max, test method, conditions).
- Governance lifecycle: DRAFT -> UNDER_REVIEW -> VERIFIED -> PUBLISHED ->
  SUPERSEDED / WITHDRAWN. Only authorised reviewers may publish.
- Verification status records whether the source document has been checked
  (unverified / verified). Unverified clauses must not be presented as
  authoritative limits.
- Organisation-scoped standards allow organisations to govern their own
  reference standards; NULL organisation_id means global reference.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    Float,
    ForeignKey,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.models.property_definition import PropertyDefinition


# Governance lifecycle values, kept as plain strings to avoid introducing a new
# Postgres enum type that complicates migrations. Enforced in the service layer.
GOVERNANCE_STATES = (
    "DRAFT",
    "UNDER_REVIEW",
    "VERIFIED",
    "PUBLISHED",
    "SUPERSEDED",
    "WITHDRAWN",
)
VERIFICATION_STATUSES = ("unverified", "verified")


class Standard(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A normative standard document (for example ASTM C618 or EN 13285)."""

    __tablename__ = "standards"

    standard_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    publisher: Mapped[str | None] = mapped_column(String(255), nullable=True)
    jurisdiction: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    material_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    application_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )
    # Governance status of the standard as a whole.
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'DRAFT'")
    )
    is_global_reference: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    # Relationships
    editions: Mapped[list[StandardEdition]] = relationship(
        back_populates="standard",
        cascade="all, delete-orphan",
    )
    organisation: Mapped[Organisation | None] = relationship()


class StandardEdition(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A published edition of a standard with effective/withdrawal dates."""

    __tablename__ = "standard_editions"

    standard_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("standards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    edition: Mapped[str] = mapped_column(String(64), nullable=False)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    withdrawal_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'DRAFT'")
    )
    supersedes_edition_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("standard_editions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_reference: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    standard: Mapped[Standard] = relationship(back_populates="editions")
    clauses: Mapped[list[StandardClause]] = relationship(
        back_populates="edition", cascade="all, delete-orphan"
    )
    supersedes: Mapped[StandardEdition | None] = relationship(
        remote_side="StandardEdition.id", foreign_keys=[supersedes_edition_id]
    )


class StandardClause(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single clause / subclause within a standard edition.

    Carries the structured requirement so that assessments can trace every
    standards-backed conclusion to a clause, and so that historical editions
    preserve the exact rule versions that were applied.
    """

    __tablename__ = "standard_clauses"

    edition_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("standard_editions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    clause_number: Mapped[str] = mapped_column(String(64), nullable=False)
    subclause_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    clause_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    requirement_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requirement_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    applicable_material: Mapped[str | None] = mapped_column(String(100), nullable=True)
    applicable_application: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    required_property_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_property_definitions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    min_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    test_method: Mapped[str | None] = mapped_column(String(255), nullable=True)
    test_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    applicability: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )

    # Relationships
    edition: Mapped[StandardEdition] = relationship(back_populates="clauses")
    required_property: Mapped[PropertyDefinition | None] = relationship()


# ---------------------------------------------------------------------------
# Back-reference completeness for existing models (added via migration)
# ---------------------------------------------------------------------------

# ``ApplicationRequirement`` gains an optional ``standard_clause_id`` foreign key
# so each requirement can be traced to a clause. This is declared here so the
# ORM relationship is available; the column itself is added by migration
# ``0009_standards_intelligence``. See that migration for the DDL.
_STANDARD_CLAUSE_REQUIREMENT_NOTE = """
ApplicationRequirement.standard_clause_id (nullable FK -> standard_clauses.id)
is added by migration 0009_standards_intelligence and wired into the
ApplicationRequirement model via the relationship below when the model file is
updated alongside this module. The FK is optional so existing requirements
without a standards source remain valid.
"""
