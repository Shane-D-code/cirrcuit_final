from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.ingestion.models.document import (
    DocumentFormat,
    DocumentStatus,
    IndustrialDocument,
    ProcessingStatus,
)
from app.modules.ingestion.models.job import IngestionJob
from app.modules.ingestion.schemas.job import IngestionJobRead


class IngestionDocumentRead(BaseModel):
    id: UUID
    organisation_id: UUID
    uploaded_by: UUID
    uploaded_by_name: str | None
    original_filename: str
    mime_type: str
    detected_format: DocumentFormat
    file_extension: str
    file_size_bytes: int
    sha256_checksum: str
    status: DocumentStatus
    processing_status: ProcessingStatus
    upload_source: str
    document_category: str | None
    description: str | None
    source_reference: str | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None
    latest_job: IngestionJobRead | None

    @classmethod
    def from_model(
        cls,
        document: IndustrialDocument,
        *,
        uploaded_by_name: str | None,
        latest_job: IngestionJob | None,
    ) -> IngestionDocumentRead:
        return cls(
            id=document.id,
            organisation_id=document.organisation_id,
            uploaded_by=document.uploaded_by,
            uploaded_by_name=uploaded_by_name,
            original_filename=document.original_filename,
            mime_type=document.mime_type,
            detected_format=document.detected_format,
            file_extension=document.file_extension,
            file_size_bytes=document.file_size_bytes,
            sha256_checksum=document.sha256_checksum,
            status=document.status,
            processing_status=document.processing_status,
            upload_source=document.upload_source,
            document_category=document.document_category,
            description=document.description,
            source_reference=document.source_reference,
            created_at=document.created_at,
            updated_at=document.updated_at,
            deleted_at=document.deleted_at,
            latest_job=(
                IngestionJobRead.model_validate(latest_job)
                if latest_job is not None
                else None
            ),
        )


class IngestionDocumentList(BaseModel):
    items: list[IngestionDocumentRead]
    total: int
    page: int
    page_size: int
    total_pages: int


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    filename: str
    detected_format: DocumentFormat
    size: int
    checksum: str
    upload_status: str
    processing_job_id: UUID
    processing_status: ProcessingStatus


class IngestionDocumentUpdate(BaseModel):
    """Schema for updating mutable document metadata.

    Only ``document_category``, ``description`` and ``source_reference``
    are editable; identity fields (filename, checksum, format, size) are
    immutable once registered.
    """

    model_config = ConfigDict(extra="forbid")

    document_category: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    source_reference: str | None = Field(default=None, max_length=255)
