from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.ingestion.models.job import IngestionJobStatus, IngestionJobType


class IngestionJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    document_id: UUID
    job_type: IngestionJobType
    status: IngestionJobStatus
    progress_percentage: int
    current_stage: str | None
    attempt_count: int
    max_attempts: int
    error_code: str | None
    error_message: str | None
    duration_ms: int | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    updated_at: datetime


class IngestionJobList(BaseModel):
    items: list[IngestionJobRead]
    total: int
    page: int
    page_size: int
    total_pages: int
