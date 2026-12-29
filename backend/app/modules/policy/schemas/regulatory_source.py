"""Pydantic schemas for regulatory sources."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class RegulatorySourceBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    authority_id: UUID
    name: str = Field(min_length=1, max_length=255)
    url: str = Field(min_length=1)
    access_terms: str | None = None
    rate_limit_guidance: str | None = None
    reliability_score: float | None = None


class RegulatorySourceCreate(RegulatorySourceBase):
    """Schema for creating a regulatory source."""


class RegulatorySourceUpdate(BaseModel):
    """Schema for updating a regulatory source."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    url: str | None = Field(default=None, min_length=1)
    access_terms: str | None = None
    rate_limit_guidance: str | None = None
    reliability_score: float | None = None


class RegulatorySourceRead(BaseModel):
    id: str
    authority_id: str
    name: str
    url: str
    access_terms: str | None
    rate_limit_guidance: str | None
    reliability_score: float | None
    last_monitored_at: str | None
    created_at: str
    updated_at: str


def serialize_source(source: Any) -> RegulatorySourceRead:
    return RegulatorySourceRead(
        id=str(source.id),
        authority_id=str(source.authority_id),
        name=source.name,
        url=source.url,
        access_terms=source.access_terms,
        rate_limit_guidance=source.rate_limit_guidance,
        reliability_score=source.reliability_score,
        last_monitored_at=_iso(source.last_monitored_at),
        created_at=_iso(source.created_at) or "",
        updated_at=_iso(source.updated_at) or "",
    )
