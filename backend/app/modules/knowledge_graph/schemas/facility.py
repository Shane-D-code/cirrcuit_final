"""Batch 04: Facility schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge_graph.models.enums import (
    FacilityDataSource,
    FacilityStatus,
    FacilityVerificationStatus,
)


class FacilityBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    facility_type: str | None = Field(default=None, max_length=64)
    industrial_sector: str | None = Field(default=None, max_length=100)
    address: str | None = None
    country: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    status: str = Field(default=FacilityStatus.ACTIVE, max_length=32)
    description: str | None = None
    verification_status: str = Field(
        default=FacilityVerificationStatus.UNVERIFIED, max_length=32
    )
    data_source: str = Field(default=FacilityDataSource.USER_ENTERED, max_length=64)


class FacilityCreate(FacilityBase):
    model_config = ConfigDict(extra="forbid")


class FacilityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    facility_type: str | None = Field(default=None, max_length=64)
    industrial_sector: str | None = Field(default=None, max_length=100)
    address: str | None = None
    country: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    latitude: float | None = None
    longitude: float | None = None
    status: str | None = Field(default=None, max_length=32)
    description: str | None = None
    verification_status: str | None = Field(default=None, max_length=32)
    data_source: str | None = Field(default=None, max_length=64)


class FacilityRead(FacilityBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    created_at: datetime
    updated_at: datetime

    @property
    def is_verified(self) -> bool:
        return self.verification_status == FacilityVerificationStatus.VERIFIED

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None


class FacilityVerification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_status: str = Field(max_length=32)


__all__ = [
    "FacilityBase",
    "FacilityCreate",
    "FacilityRead",
    "FacilityUpdate",
    "FacilityVerification",
]
