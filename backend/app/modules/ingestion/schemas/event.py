from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.modules.ingestion.models.event import DocumentProcessingEvent


class ProcessingEventRead(BaseModel):
    id: UUID
    organisation_id: UUID
    document_id: UUID
    job_id: UUID | None
    event_type: str
    stage: str | None
    message: str | None
    metadata: dict[str, Any]
    created_at: datetime

    @classmethod
    def from_model(cls, event: DocumentProcessingEvent) -> ProcessingEventRead:
        return cls(
            id=event.id,
            organisation_id=event.organisation_id,
            document_id=event.document_id,
            job_id=event.job_id,
            event_type=event.event_type,
            stage=event.stage,
            message=event.message,
            metadata=event.event_metadata,
            created_at=event.created_at,
        )
