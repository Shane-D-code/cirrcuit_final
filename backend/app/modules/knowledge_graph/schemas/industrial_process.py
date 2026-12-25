"""Batch 04: IndustrialProcess schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge_graph.models.enums import (
    IndustrialProcessStatus,
)


class IndustrialProcessBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    process_code: str = Field(min_length=1, max_length=64)
    process_name: str = Field(min_length=1, max_length=255)
    process_category: str | None = Field(default=None, max_length=64)
    description: str | None = None
    industrial_sector: str | None = Field(default=None, max_length=100)
    facility_id: UUID
    status: str = Field(default=IndustrialProcessStatus.ACTIVE, max_length=32)
    process_version: str = Field(default="1.0", max_length=64)
    evidence_reference: str | None = Field(default=None, max_length=255)


class IndustrialProcessCreate(IndustrialProcessBase):
    model_config = ConfigDict(extra="forbid")


class IndustrialProcessUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    process_code: str | None = Field(default=None, min_length=1, max_length=64)
    process_name: str | None = Field(default=None, min_length=1, max_length=255)
    process_category: str | None = Field(default=None, max_length=64)
    description: str | None = None
    industrial_sector: str | None = Field(default=None, max_length=100)
    status: str | None = Field(default=None, max_length=32)
    process_version: str | None = Field(default=None, max_length=64)
    evidence_reference: str | None = Field(default=None, max_length=255)


class IndustrialProcessRead(IndustrialProcessBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    created_at: datetime
    updated_at: datetime

    @property
    def is_active(self) -> bool:
        return self.status == IndustrialProcessStatus.ACTIVE


__all__ = [
    "IndustrialProcessBase",
    "IndustrialProcessCreate",
    "IndustrialProcessRead",
    "IndustrialProcessUpdate",
]
