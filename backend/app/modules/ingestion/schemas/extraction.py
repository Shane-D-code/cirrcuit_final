from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.ingestion.models.extraction import (
    ExtractionStatus,
    JobStageStatus,
    QualityFindingSeverity,
)


class ExtractionPageRead(BaseModel):
    page_number: int
    text: str
    is_scanned: bool
    source: str
    ocr_confidence: float | None = None


class ExtractionTableRead(BaseModel):
    table_id: str
    page_number: int | None
    headers: list[str]
    rows: list[dict[str, str]]
    source: str = "native"


class MaterialCandidateRead(BaseModel):
    name: str
    canonical_name: str | None
    category_candidate: str | None
    source_text: str
    page_number: int | None
    confidence: float


class ExtractedMeasurementRead(BaseModel):
    property_name: str
    canonical_property: str | None
    raw_value: str
    numeric_value: float | None
    raw_unit: str | None
    canonical_unit: str | None
    normalised_value: float | None
    measurement_basis: str | None
    source_text: str
    page_number: int | None
    table_identifier: str | None
    confidence: float


class JobStageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    stage_name: str
    status: JobStageStatus
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    attempt_number: int
    error_classification: str | None
    error_code: str | None
    message: str | None
    created_at: datetime


class QualityFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    extraction_result_id: UUID
    organisation_id: UUID
    document_id: UUID
    finding_code: str
    severity: QualityFindingSeverity
    description: str
    related_evidence_ids: list[UUID]
    related_property_ids: list[UUID]
    blocks_downstream_use: bool
    created_at: datetime


class ExtractionResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    document_id: UUID
    job_id: UUID | None
    extractor_version: str
    extraction_version: str
    status: ExtractionStatus
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    summary: dict[str, Any]
    materials: list[MaterialCandidateRead]
    measurements: list[ExtractedMeasurementRead]
    pages: list[ExtractionPageRead]
    tables: list[ExtractionTableRead]
    full_text: str
    has_scanned_pages: bool
    warnings: list[str]
    errors: list[str]
    created_at: datetime


class ExtractionResultSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    status: ExtractionStatus
    extractor_version: str
    extraction_version: str
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    summary: dict[str, Any]
    created_at: datetime


class ExtractionVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    extraction_result_id: UUID
    organisation_id: UUID
    document_id: UUID
    job_id: UUID | None
    pipeline_version: str
    extractor_versions: dict[str, Any]
    ocr_engine: str | None
    ocr_engine_version: str | None
    config_fingerprint: str | None
    triggered_by: str | None
    triggered_by_user_id: UUID | None
    creation_timestamp: datetime
    is_active: bool
    extraction_status: str
    created_at: datetime


class ExtractionVersionCompare(BaseModel):
    from_version: ExtractionVersionRead
    to_version: ExtractionVersionRead
    materials_added: list[str]
    materials_removed: list[str]
    properties_added: list[str]
    properties_removed: list[str]
    properties_changed: list[dict[str, Any]]


class ExtractionResultList(BaseModel):
    items: list[ExtractionResultSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class JobStageList(BaseModel):
    items: list[JobStageRead]
    total: int


class QualityFindingList(BaseModel):
    items: list[QualityFindingRead]
    total: int


class ExtractionVersionList(BaseModel):
    items: list[ExtractionVersionRead]
    total: int


class JobRetryResponse(BaseModel):
    job_id: UUID
    status: str
    message: str


class JobCancelResponse(BaseModel):
    job_id: UUID
    status: str
    message: str


class ExtractionStartResponse(BaseModel):
    extraction_result_id: UUID
    job_id: UUID | None
    status: str
    message: str


class SupportedUnitsRead(BaseModel):
    units: dict[str, str]


class UnitParseResultRead(BaseModel):
    raw_unit: str | None
    canonical_unit: str | None
    category: str | None
    raw_value: str
    numeric_value: float | None
    normalised_value: float | None
    base_unit: str | None
    ambiguous: bool
