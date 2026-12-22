from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.ingestion.models.extraction import EvidenceType


class EvidenceRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    document_id: UUID
    extraction_result_id: UUID | None
    evidence_type: EvidenceType
    page_number: int | None
    section_heading: str | None
    table_identifier: str | None
    row_identifier: str | None
    column_identifier: str | None
    cell_reference: str | None
    bounding_box: dict[str, Any] | None
    source_text: str | None
    normalized_text: str | None
    extraction_method: str | None
    extraction_confidence: float | None
    created_at: datetime


class EvidenceRecordList(BaseModel):
    items: list[EvidenceRecordRead]
    total: int
    page: int
    page_size: int
    total_pages: int
