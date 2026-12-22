from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.ingestion.models.extraction import ExtractionStatus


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


class ExtractionResultList(BaseModel):
    items: list[ExtractionResultSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class ExtractionStartResponse(BaseModel):
    extraction_result_id: UUID
    job_id: UUID | None
    status: str
    message: str


class UnitParseResultRead(BaseModel):
    raw_unit: str | None
    canonical_unit: str | None
    category: str | None
    raw_value: str
    numeric_value: float | None
    normalised_value: float | None
    base_unit: str | None
    ambiguous: bool


class SupportedUnitsRead(BaseModel):
    units: dict[str, str]
