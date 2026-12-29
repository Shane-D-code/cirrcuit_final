"""Pydantic schemas for policy clauses."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class PolicyClauseBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: UUID
    document_version_id: UUID | None = None
    clause_reference: str = Field(min_length=1, max_length=128)
    clause_title: str | None = Field(default=None, max_length=255)
    clause_type: Literal["OBLIGATION", "PROHIBITION", "PERMISSION", "EXCEPTION", "EXEMPTION", "DEFINITION", "CONDITION"] = Field(
        min_length=1, max_length=32
    )
    clause_text: str = Field(min_length=1)
    page_number: int | None = None
    section_heading: str | None = Field(default=None, max_length=255)
    bounding_box: dict[str, Any] | None = None
    extraction_confidence: float | None = None
    verification_status: Literal["unverified", "verified"] = Field(
        default="unverified", max_length=32
    )
    review_status: str = Field(default="pending", max_length=32)
    supersedes_clause_id: UUID | None = None
    organisation_id: UUID | None = None


class PolicyClauseCreate(PolicyClauseBase):
    """Schema for creating a policy clause."""


class PolicyClauseUpdate(BaseModel):
    """Schema for updating a policy clause."""

    model_config = ConfigDict(extra="forbid")

    clause_title: str | None = Field(default=None, max_length=255)
    clause_type: Literal["OBLIGATION", "PROHIBITION", "PERMISSION", "EXCEPTION", "EXEMPTION", "DEFINITION", "CONDITION"] | None = Field(
        default=None, min_length=1, max_length=32
    )
    clause_text: str | None = Field(default=None, min_length=1)
    page_number: int | None = None
    section_heading: str | None = Field(default=None, max_length=255)
    bounding_box: dict[str, Any] | None = None
    extraction_confidence: float | None = None
    verification_status: Literal["unverified", "verified"] | None = Field(
        default=None, max_length=32
    )
    review_status: str | None = Field(default=None, max_length=32)
    supersedes_clause_id: UUID | None = None


class PolicyClauseRead(BaseModel):
    id: str
    document_id: str
    document_version_id: str | None
    clause_reference: str
    clause_title: str | None
    clause_type: str
    clause_text: str
    page_number: int | None
    section_heading: str | None
    bounding_box: dict[str, Any] | None
    extraction_confidence: float | None
    verification_status: str
    review_status: str
    supersedes_clause_id: str | None
    organisation_id: str | None
    created_at: str
    updated_at: str


def serialize_clause(clause: Any) -> PolicyClauseRead:
    return PolicyClauseRead(
        id=str(clause.id),
        document_id=str(clause.document_id),
        document_version_id=(
            str(clause.document_version_id) if clause.document_version_id else None
        ),
        clause_reference=clause.clause_reference,
        clause_title=clause.clause_title,
        clause_type=clause.clause_type,
        clause_text=clause.clause_text,
        page_number=clause.page_number,
        section_heading=clause.section_heading,
        bounding_box=clause.bounding_box,
        extraction_confidence=clause.extraction_confidence,
        verification_status=clause.verification_status,
        review_status=clause.review_status,
        supersedes_clause_id=(
            str(clause.supersedes_clause_id) if clause.supersedes_clause_id else None
        ),
        organisation_id=(
            str(clause.organisation_id) if clause.organisation_id else None
        ),
        created_at=_iso(clause.created_at) or "",
        updated_at=_iso(clause.updated_at) or "",
    )
