"""Batch 04: Common knowledge graph schemas."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=500)


class PaginatedResponse(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str


class NodeTypeOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str
    label: str


class RelationshipTypeOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str
    label: str


__all__ = [
    "MessageResponse",
    "NodeTypeOption",
    "PaginatedResponse",
    "PaginationParams",
    "RelationshipTypeOption",
]
