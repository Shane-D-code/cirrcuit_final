"""Batch 04: IndustrialSymbiosisPathway schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge_graph.models.enums import PathwayStatus


class PathwayStageBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stage_order: int = Field(ge=1)
    stage_type: str
    node_id: UUID | None = None
    relationship_id: UUID | None = None
    description: str | None = None
    evidence_reference: str | None = Field(default=None, max_length=255)
    status: str = Field(default="PROPOSED", max_length=32)


class PathwayStageCreate(PathwayStageBase):
    model_config = ConfigDict(extra="forbid")


class PathwayStageRead(PathwayStageBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pathway_id: UUID
    created_at: datetime
    updated_at: datetime


class IndustrialSymbiosisPathwayBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pathway_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    starting_node_id: UUID
    ending_node_id: UUID
    pathway_status: str = Field(default=PathwayStatus.PROPOSED, max_length=32)
    pathway_version: str = Field(default="1.0", max_length=64)
    evidence_references: str | None = None


class IndustrialSymbiosisPathwayCreate(IndustrialSymbiosisPathwayBase):
    model_config = ConfigDict(extra="forbid")

    stages: list[PathwayStageCreate] = Field(default_factory=list)


class IndustrialSymbiosisPathwayUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pathway_name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    pathway_status: str | None = Field(default=None, max_length=32)
    pathway_version: str | None = Field(default=None, max_length=64)
    evidence_references: str | None = None


class IndustrialSymbiosisPathwayRead(IndustrialSymbiosisPathwayBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    reviewed_by_user_id: UUID | None
    reviewed_at: datetime | None
    review_notes: str | None
    created_at: datetime
    updated_at: datetime

    @property
    def is_verified(self) -> bool:
        return self.pathway_status == PathwayStatus.VERIFIED


class PathwayReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pathway_status: str
    review_notes: str | None = None


__all__ = [
    "IndustrialSymbiosisPathwayBase",
    "IndustrialSymbiosisPathwayCreate",
    "IndustrialSymbiosisPathwayRead",
    "IndustrialSymbiosisPathwayUpdate",
    "PathwayReview",
    "PathwayStageCreate",
    "PathwayStageRead",
]
