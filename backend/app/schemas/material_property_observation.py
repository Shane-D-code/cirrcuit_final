from __future__ import annotations

from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Observation status values as StrEnum for runtime use


class ObservationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    PENDING_REVIEW = "PENDING_REVIEW"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


# Measurement basis values as Literal for type hints
MeasurementBasis = str


class MaterialPropertyObservationCreate(BaseModel):
    """Schema for creating a material property observation."""

    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    material_concept_id: UUID
    property_definition_id: UUID
    property_name: str = Field(min_length=1)
    canonical_property: str | None = None
    raw_value: str = Field(min_length=1)
    numeric_value: float | None = None
    text_value: str | None = None
    boolean_value: bool | None = None
    raw_unit: str | None = None
    canonical_unit: str | None = None
    normalised_value: float | None = None
    measurement_basis: str | None = None
    measurement_method: str | None = None
    test_standard: str | None = None
    sample_identifier: str | None = None
    sample_date: str | None = None  # ISO 8601 date/time string
    measurement_date: str | None = None  # ISO 8601 date/time string
    observed_at: str | None = None  # ISO 8601 datetime string
    source_type: str | None = None
    evidence_record_id: UUID | None = None
    extraction_version_id: UUID | None = None
    organisation_id: UUID | None = None
    facility_reference: str | None = None
    observation_status: ObservationStatus = ObservationStatus.UNVERIFIED
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    measurement_condition_id: UUID | None = None


class MaterialPropertyObservationUpdate(BaseModel):
    """Schema for updating a material property observation."""

    model_config = ConfigDict(extra="forbid")

    numeric_value: float | None = None
    text_value: str | None = None
    boolean_value: bool | None = None
    raw_unit: str | None = None
    canonical_unit: str | None = None
    normalised_value: float | None = None
    measurement_basis: str | None = None
    measurement_method: str | None = None
    test_standard: str | None = None
    sample_identifier: str | None = None
    sample_date: str | None = None
    measurement_date: str | None = None
    observed_at: str | None = None
    source_type: str | None = None
    evidence_record_id: UUID | None = None
    extraction_version_id: UUID | None = None
    organisation_id: UUID | None = None
    facility_reference: str | None = None
    observation_status: ObservationStatus | None = None
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    measurement_condition_id: UUID | None = None


class MaterialPropertyObservationRead(BaseModel):
    """Schema for reading a material property observation."""

    id: str
    material_profile_id: str
    material_concept_id: str
    property_definition_id: str
    property_name: str
    canonical_property: str | None
    raw_value: str
    numeric_value: float | None
    text_value: str | None
    boolean_value: bool | None
    raw_unit: str | None
    canonical_unit: str | None
    normalised_value: float | None
    measurement_basis: str | None
    measurement_method: str | None
    test_standard: str | None
    sample_identifier: str | None
    sample_date: str | None
    measurement_date: str | None
    observed_at: str
    source_type: str | None
    evidence_record_id: str | None
    extraction_version_id: str | None
    organisation_id: str
    facility_reference: str | None
    observation_status: ObservationStatus
    confidence_score: float | None
    measurement_condition_id: str | None
    measurement_condition: MeasurementConditionRead | None = None
    is_superseded: bool = False
    superseded_by_version_id: str | None = None
    validation_outcome: str | None = None
    validation_messages: list[str] = []
    validation_warnings: list[str] = []
    dimension_compatibility: str | None = None
    source_reliability_classification: str | None = None
    created_at: str
    updated_at: str


class MaterialPropertyObservationSummary(BaseModel):
    """Summary schema for observation listing."""

    id: str
    property_name: str
    raw_value: str
    canonical_unit: str | None
    observation_status: ObservationStatus
    confidence_score: float | None
    verified: bool | None


class SupersedeObservationRequest(BaseModel):
    """Optional body for superseding an observation."""

    model_config = ConfigDict(extra="ignore")

    correction_reason: str | None = None
    corrected_by_user_id: UUID | None = None
    new_observation_data: dict[str, Any] | None = None


class CompareObservationsRequest(BaseModel):
    """Body for comparing two observations for comparability."""

    model_config = ConfigDict(extra="ignore")

    obs_a_id: UUID | None = None
    obs_b_id: UUID | None = None
    observation_id_a: UUID | None = None
    observation_id_b: UUID | None = None
    allow_unit_conversion: bool = True
    require_same_basis: bool = True
    allow_different_conditions: bool = False
    minimum_confidence: float = 0.0


class MeasurementConditionCreate(BaseModel):
    """Schema for creating measurement conditions."""

    model_config = ConfigDict(extra="forbid")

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


class MeasurementConditionUpdate(BaseModel):
    """Schema for updating measurement conditions."""

    model_config = ConfigDict(extra="forbid")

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


class MeasurementConditionRead(BaseModel):
    """Schema for reading measurement conditions."""

    id: str
    temperature_celsius: float | None
    pressure_pa: float | None
    moisture_basis: str | None
    dry_wet_basis: str | None
    sample_preparation: str | None
    particle_size_fraction: str | None
    test_method: str | None
    testing_standard: str | None
    instrument_or_laboratory: str | None
    measurement_duration_minutes: int | None
    environmental_conditions: str | None
    created_at: str
    updated_at: str


MaterialPropertyObservationRead.model_rebuild()
