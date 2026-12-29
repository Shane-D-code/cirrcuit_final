"""Pydantic schemas for material alias management."""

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


class MaterialAliasBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_concept_id: UUID
    alias_name: str = Field(min_length=1, max_length=255)
    alias_type: str = Field(default="SYNONYM", min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=512)
    organisation_id: UUID | None = None


class MaterialAliasCreate(MaterialAliasBase):
    """Schema for creating a material alias."""


class MaterialAliasUpdate(BaseModel):
    """Schema for updating a material alias."""

    model_config = ConfigDict(extra="forbid")

    alias_name: str | None = Field(default=None, min_length=1, max_length=255)
    alias_type: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=4000)
    source_reference: str | None = Field(default=None, max_length=512)
    is_verified: bool | None = None


class MaterialAliasRead(BaseModel):
    """Schema for reading a material alias."""

    id: str
    material_concept_id: str
    alias_name: str
    alias_type: str
    description: str | None
    source_reference: str | None
    organisation_id: str | None
    is_verified: bool
    verified_by_user_id: str | None
    verified_at: str | None
    created_at: str
    updated_at: str


class MaterialAliasListResponse(BaseModel):
    """Paginated material alias listing."""

    items: list[MaterialAliasRead]
    total: int
    page: int
    page_size: int
    total_pages: int


def serialize_alias(alias: Any) -> MaterialAliasRead:
    return MaterialAliasRead(
        id=str(alias.id),
        material_concept_id=str(alias.material_concept_id),
        alias_name=alias.alias_name,
        alias_type=alias.alias_type,
        description=alias.description,
        source_reference=alias.source_reference,
        organisation_id=(str(alias.organisation_id) if alias.organisation_id else None),
        is_verified=bool(alias.is_verified),
        verified_by_user_id=(
            str(alias.verified_by_user_id) if alias.verified_by_user_id else None
        ),
        verified_at=_iso(alias.verified_at),
        created_at=_iso(alias.created_at) or "",
        updated_at=_iso(alias.updated_at) or "",
    )
