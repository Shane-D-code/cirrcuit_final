"""Pydantic schemas for application requirement versioning."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


class ApplicationRequirementVersionRead(BaseModel):
    """Schema for reading a requirement version."""

    id: str
    requirement_id: str
    version_number: int
    snapshot_data: dict[str, Any] | None = None
    changed_by_user_id: str | None = None
    change_reason: str | None = None
    created_at: str
    updated_at: str


class ApplicationRequirementVersionListResponse(BaseModel):
    """Requirement version listing."""

    items: list[ApplicationRequirementVersionRead]
    total: int


class RequirementVersionCreateRequest(BaseModel):
    """Request to create a new requirement version (snapshot current state)."""

    model_config = ConfigDict(extra="forbid")

    change_reason: str | None = Field(default=None, max_length=4000)


def serialize_requirement_version(version: Any) -> ApplicationRequirementVersionRead:
    return ApplicationRequirementVersionRead(
        id=str(version.id),
        requirement_id=str(version.requirement_id),
        version_number=version.version_number,
        snapshot_data=version.snapshot_data,
        changed_by_user_id=(
            str(version.changed_by_user_id) if version.changed_by_user_id else None
        ),
        change_reason=version.change_reason,
        created_at=_iso(version.created_at) or "",
        updated_at=_iso(version.updated_at) or "",
    )
