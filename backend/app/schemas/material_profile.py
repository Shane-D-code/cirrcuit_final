from __future__ import annotations

from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Profile type values as Literal for type hints
MaterialProfileType = Literal[
    "GLOBAL_REFERENCE", "ORGANISATION", "FACILITY", "BATCH", "HISTORICAL"
]

# Measurement basis values as Literal for type hints
MeasurementBasis = Literal["dry", "wet", "as-received", "other"]

# Observation status values as Literal for type hints
ObservationStatus = Literal[
    "VERIFIED", "UNVERIFIED", "PENDING_REVIEW", "REJECTED", "SUPERSEDED"
]


class MaterialProfileStatus(StrEnum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"
    SUPERSEDED = "SUPERSEDED"


class MaterialProfileCreate(BaseModel):
    """Schema for creating a material profile."""

    model_config = ConfigDict(extra="forbid")

    material_concept_id: UUID
    profile_type: MaterialProfileType
    profile_name: str = Field(min_length=1)
    description: str | None = None
    geographic_scope: str | None = None
    industrial_sector: str | None = None
    facility_reference: str | None = None
    source_classification: str | None = None
    organisation_id: UUID | None = None
    profile_status: MaterialProfileStatus = MaterialProfileStatus.ACTIVE


class MaterialProfileUpdate(BaseModel):
    """Schema for updating a material profile."""

    model_config = ConfigDict(extra="forbid")

    profile_name: str | None = Field(default=None, min_length=1)
    description: str | None = None
    geographic_scope: str | None = None
    industrial_sector: str | None = None
    facility_reference: str | None = None
    source_classification: str | None = None
    profile_status: MaterialProfileStatus | None = None


class MaterialProfileRead(BaseModel):
    """Schema for reading a material profile."""

    id: str
    material_concept_id: str
    organisation_id: str | None
    profile_type: MaterialProfileType
    profile_name: str
    description: str | None
    geographic_scope: str | None
    industrial_sector: str | None
    facility_reference: str | None
    source_classification: str | None
    profile_status: MaterialProfileStatus
    created_at: str
    updated_at: str
    observation_count: int | None = None


class MaterialProfileSummary(BaseModel):
    """Summary schema for material profile listing."""

    id: str
    material_concept_id: str
    profile_type: MaterialProfileType
    profile_name: str
    profile_status: MaterialProfileStatus
    organisation_id: str | None
    observation_count: int | None = None


class MaterialProfileListResponse(BaseModel):
    """Paginated material profile listing."""

    items: list[MaterialProfileSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class MaterialProfileMeasurementConditions(BaseModel):
    """Schema for measurement conditions within a profile."""

    temperature_celsius: float | None = None
    pressure_pa: float | None = None
    moisture_basis: str | None = None
    dry_wet_basis: str | None = None
    sample_preparation: str | None = None
    particle_size_fraction: str | None = None
    test_method: str | None = None
    testing_standard: str | None = None
    instrument_or_laboratory: str | None = None
    measurement_duration_minutes: int | None = None
    environmental_conditions: str | None = None
