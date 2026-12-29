"""Pydantic schemas for the standards intelligence module.

Contracts for standards, editions and clauses. Every field maps 1:1 to the
corresponding model column so API responses are directly traceable to the
database. ``extra="forbid"`` is used on all write schemas to reject unknown
fields.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


# ── Governance / verification constants ──────────────────────────────────────

GOVERNANCE_STATES = (
    "DRAFT",
    "UNDER_REVIEW",
    "VERIFIED",
    "PUBLISHED",
    "SUPERSEDED",
    "WITHDRAWN",
)
VERIFICATION_STATUSES = ("unverified", "verified")


# ── Standard schemas ─────────────────────────────────────────────────────────


class StandardBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    standard_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    publisher: str | None = Field(default=None, max_length=255)
    jurisdiction: str | None = Field(default=None, max_length=100)
    industry: str | None = Field(default=None, max_length=100)
    material_category: str | None = Field(default=None, max_length=100)
    application_category: str | None = Field(default=None, max_length=100)
    source_reference: str | None = Field(default=None, max_length=2000)
    verification_status: str = Field(default="unverified", max_length=32)
    status: str = Field(default="DRAFT", max_length=32)
    is_global_reference: bool = True
    organisation_id: UUID | None = None


class StandardCreate(StandardBase):
    """Schema for creating a standard."""


class StandardUpdate(BaseModel):
    """Schema for updating a standard."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    publisher: str | None = Field(default=None, max_length=255)
    jurisdiction: str | None = Field(default=None, max_length=100)
    industry: str | None = Field(default=None, max_length=100)
    material_category: str | None = Field(default=None, max_length=100)
    application_category: str | None = Field(default=None, max_length=100)
    source_reference: str | None = Field(default=None, max_length=2000)
    verification_status: str | None = Field(default=None, max_length=32)
    status: str | None = Field(default=None, max_length=32)
    is_global_reference: bool | None = None
    organisation_id: UUID | None = None


class StandardRead(BaseModel):
    id: str
    standard_id: str
    title: str
    publisher: str | None
    jurisdiction: str | None
    industry: str | None
    material_category: str | None
    application_category: str | None
    source_reference: str | None
    verification_status: str
    status: str
    is_global_reference: bool
    organisation_id: str | None
    created_at: str
    updated_at: str


# ── Standard edition schemas ─────────────────────────────────────────────────


class StandardEditionBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    edition: str = Field(min_length=1, max_length=64)
    publication_date: date | None = None
    effective_date: date | None = None
    withdrawal_date: date | None = None
    status: str = Field(default="DRAFT", max_length=32)
    supersedes_edition_id: UUID | None = None
    source_reference: str | None = Field(default=None, max_length=2000)


class StandardEditionCreate(StandardEditionBase):
    """Schema for creating an edition."""


class StandardEditionUpdate(BaseModel):
    """Schema for updating an edition."""

    model_config = ConfigDict(extra="forbid")

    edition: str | None = Field(default=None, min_length=1, max_length=64)
    publication_date: date | None = None
    effective_date: date | None = None
    withdrawal_date: date | None = None
    status: str | None = Field(default=None, max_length=32)
    supersedes_edition_id: UUID | None = None
    source_reference: str | None = Field(default=None, max_length=2000)


class StandardEditionRead(BaseModel):
    id: str
    standard_id: str
    edition: str
    publication_date: str | None
    effective_date: str | None
    withdrawal_date: str | None
    status: str
    supersedes_edition_id: str | None
    source_reference: str | None
    created_at: str
    updated_at: str


# ── Standard clause schemas ──────────────────────────────────────────────────


class StandardClauseBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clause_number: str = Field(min_length=1, max_length=64)
    subclause_number: str | None = Field(default=None, max_length=64)
    clause_title: str | None = Field(default=None, max_length=255)
    requirement_id: str | None = Field(default=None, max_length=64)
    requirement_description: str | None = Field(default=None, max_length=4000)
    applicable_material: str | None = Field(default=None, max_length=100)
    applicable_application: str | None = Field(default=None, max_length=100)
    required_property_id: UUID | None = None
    unit: str | None = Field(default=None, max_length=64)
    min_value: float | None = None
    max_value: float | None = None
    test_method: str | None = Field(default=None, max_length=255)
    test_conditions: str | None = Field(default=None, max_length=4000)
    applicability: str | None = Field(default=None, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=2000)
    verification_status: str = Field(default="unverified", max_length=32)


class StandardClauseCreate(StandardClauseBase):
    """Schema for creating a clause."""


class StandardClauseUpdate(BaseModel):
    """Schema for updating a clause."""

    model_config = ConfigDict(extra="forbid")

    clause_number: str | None = Field(default=None, min_length=1, max_length=64)
    subclause_number: str | None = Field(default=None, max_length=64)
    clause_title: str | None = Field(default=None, max_length=255)
    requirement_id: str | None = Field(default=None, max_length=64)
    requirement_description: str | None = Field(default=None, max_length=4000)
    applicable_material: str | None = Field(default=None, max_length=100)
    applicable_application: str | None = Field(default=None, max_length=100)
    required_property_id: UUID | None = None
    unit: str | None = Field(default=None, max_length=64)
    min_value: float | None = None
    max_value: float | None = None
    test_method: str | None = Field(default=None, max_length=255)
    test_conditions: str | None = Field(default=None, max_length=4000)
    applicability: str | None = Field(default=None, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=2000)
    verification_status: str | None = Field(default=None, max_length=32)


class StandardClauseRead(BaseModel):
    id: str
    edition_id: str
    clause_number: str
    subclause_number: str | None
    clause_title: str | None
    requirement_id: str | None
    requirement_description: str | None
    applicable_material: str | None
    applicable_application: str | None
    required_property_id: str | None
    unit: str | None
    min_value: float | None
    max_value: float | None
    test_method: str | None
    test_conditions: str | None
    applicability: str | None
    source_reference: str | None
    verification_status: str
    created_at: str
    updated_at: str


# ── Governance action schemas ────────────────────────────────────────────────


class StandardReviewAction(BaseModel):
    """Governance state transition action for a standard or edition."""

    model_config = ConfigDict(extra="forbid")

    status: str = Field(
        description="Target governance state: DRAFT | UNDER_REVIEW | VERIFIED | PUBLISHED | SUPERSEDED | WITHDRAWN"
    )
    review_notes: str | None = Field(default=None, max_length=4000)


# ── Serialisation helpers ────────────────────────────────────────────────────


def serialize_standard(standard: Any) -> StandardRead:
    return StandardRead(
        id=str(standard.id),
        standard_id=standard.standard_id,
        title=standard.title,
        publisher=standard.publisher,
        jurisdiction=standard.jurisdiction,
        industry=standard.industry,
        material_category=standard.material_category,
        application_category=standard.application_category,
        source_reference=standard.source_reference,
        verification_status=standard.verification_status,
        status=standard.status,
        is_global_reference=bool(standard.is_global_reference),
        organisation_id=(
            str(standard.organisation_id) if standard.organisation_id else None
        ),
        created_at=_iso(standard.created_at) or "",
        updated_at=_iso(standard.updated_at) or "",
    )


def serialize_edition(edition: Any) -> StandardEditionRead:
    return StandardEditionRead(
        id=str(edition.id),
        standard_id=str(edition.standard_id),
        edition=edition.edition,
        publication_date=_iso(edition.publication_date),
        effective_date=_iso(edition.effective_date),
        withdrawal_date=_iso(edition.withdrawal_date),
        status=edition.status,
        supersedes_edition_id=(
            str(edition.supersedes_edition_id)
            if edition.supersedes_edition_id
            else None
        ),
        source_reference=edition.source_reference,
        created_at=_iso(edition.created_at) or "",
        updated_at=_iso(edition.updated_at) or "",
    )


def serialize_clause(clause: Any) -> StandardClauseRead:
    return StandardClauseRead(
        id=str(clause.id),
        edition_id=str(clause.edition_id),
        clause_number=clause.clause_number,
        subclause_number=clause.subclause_number,
        clause_title=clause.clause_title,
        requirement_id=clause.requirement_id,
        requirement_description=clause.requirement_description,
        applicable_material=clause.applicable_material,
        applicable_application=clause.applicable_application,
        required_property_id=(
            str(clause.required_property_id) if clause.required_property_id else None
        ),
        unit=clause.unit,
        min_value=clause.min_value,
        max_value=clause.max_value,
        test_method=clause.test_method,
        test_conditions=clause.test_conditions,
        applicability=clause.applicability,
        source_reference=clause.source_reference,
        verification_status=clause.verification_status,
        created_at=_iso(clause.created_at) or "",
        updated_at=_iso(clause.updated_at) or "",
    )
