"""Batch 04: GraphNode schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge_graph.models.enums import (
    GraphNodeStatus,
)


class GraphNodeBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_type: str = Field(min_length=1, max_length=64)
    entity_id: UUID
    display_name: str = Field(min_length=1, max_length=255)
    canonical_identifier: str | None = Field(default=None, max_length=255)
    node_status: str = Field(default=GraphNodeStatus.ACTIVE, max_length=32)
    source_type: str | None = Field(default=None, max_length=64)
    description: str | None = None


class GraphNodeCreate(GraphNodeBase):
    model_config = ConfigDict(extra="forbid")

    organisation_id: UUID | None = None


class GraphNodeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=255)
    canonical_identifier: str | None = Field(default=None, max_length=255)
    node_status: str | None = Field(default=None, max_length=32)
    source_type: str | None = Field(default=None, max_length=64)
    description: str | None = None


class GraphNodeRead(GraphNodeBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID | None
    created_at: datetime
    updated_at: datetime

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None


class GraphNodeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_type: str
    entity_id: UUID
    display_name: str
    node_status: str
    source_type: str | None
    organisation_id: UUID | None
    is_global_reference: bool


class GraphNodeRegisterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    node: GraphNodeRead
    created: bool


__all__ = [
    "GraphNodeBase",
    "GraphNodeCreate",
    "GraphNodeListItem",
    "GraphNodeRead",
    "GraphNodeRegisterResponse",
    "GraphNodeUpdate",
]
