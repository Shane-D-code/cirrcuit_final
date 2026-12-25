"""Batch 04: GraphRelationship schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge_graph.models.enums import GraphRelationshipStatus


class GraphRelationshipBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_node_id: UUID
    target_node_id: UUID
    relationship_type: str = Field(min_length=1, max_length=64)
    relationship_description: str | None = None
    relationship_status: str = Field(
        default=GraphRelationshipStatus.PROPOSED, max_length=32
    )
    evidence_record_id: UUID | None = None
    verification_status: str = Field(default="UNVERIFIED", max_length=32)
    confidence_metadata: dict[str, Any] = Field(default_factory=dict)
    valid_from: datetime | None = None
    valid_until: datetime | None = None


class GraphRelationshipCreate(GraphRelationshipBase):
    model_config = ConfigDict(extra="forbid")


class GraphRelationshipUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relationship_description: str | None = None
    relationship_status: str | None = Field(default=None, max_length=32)
    verification_status: str | None = Field(default=None, max_length=32)
    confidence_metadata: dict[str, Any] | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None


class GraphRelationshipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_node_id: UUID
    target_node_id: UUID
    relationship_type: str
    relationship_description: str | None
    relationship_status: str
    organisation_id: UUID
    source_reference: str | None
    evidence_reference: UUID | None
    verification_status: str
    confidence_metadata: dict[str, Any]
    valid_from: datetime | None
    valid_until: datetime | None
    created_at: datetime
    updated_at: datetime

    @property
    def is_verified(self) -> bool:
        return self.relationship_status == GraphRelationshipStatus.VERIFIED


class GraphRelationshipVerify(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_record_id: UUID | None = None


class GraphRelationshipReject(BaseModel):
    model_config = ConfigDict(extra="forbid")


__all__ = [
    "GraphRelationshipBase",
    "GraphRelationshipCreate",
    "GraphRelationshipRead",
    "GraphRelationshipReject",
    "GraphRelationshipUpdate",
    "GraphRelationshipVerify",
]
