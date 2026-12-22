from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.ingestion.models.event import DocumentProcessingEvent
    from app.modules.ingestion.models.job import IngestionJob


class DocumentFormat(StrEnum):
    PDF = "PDF"
    DOCX = "DOCX"
    XLSX = "XLSX"
    CSV = "CSV"


class DocumentStatus(StrEnum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"
    DELETED = "DELETED"


class ProcessingStatus(StrEnum):
    UPLOADED = "UPLOADED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"


def _enum_values(enum_class: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_class]


class IndustrialDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "industrial_documents"
    __table_args__ = (
        CheckConstraint(
            "length(sha256_checksum) = 64",
            name="sha256_checksum_length",
        ),
        CheckConstraint("file_size_bytes >= 0", name="file_size_non_negative"),
        Index("ix_industrial_documents_organisation_id", "organisation_id"),
        Index("ix_industrial_documents_created_at", "created_at"),
        Index("ix_industrial_documents_sha256_checksum", "sha256_checksum"),
        Index("ix_industrial_documents_processing_status", "processing_status"),
        Index("ix_industrial_documents_status", "status"),
        Index(
            "ix_industrial_documents_org_checksum",
            "organisation_id",
            "sha256_checksum",
        ),
        Index(
            "ix_industrial_documents_org_created_at", "organisation_id", "created_at"
        ),
        # A soft-deleted document releases its checksum for a later re-upload.
        Index(
            "uq_industrial_documents_org_sha_active",
            "organisation_id",
            "sha256_checksum",
            unique=True,
            postgresql_where=text("status <> 'DELETED'"),
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    uploaded_by: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    detected_format: Mapped[DocumentFormat] = mapped_column(
        Enum(
            DocumentFormat,
            name="document_format",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
    )
    file_extension: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(
            DocumentStatus,
            name="document_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=DocumentStatus.ACTIVE,
        server_default=text("'ACTIVE'::document_status"),
    )
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(
            ProcessingStatus,
            name="document_processing_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=ProcessingStatus.UPLOADED,
        server_default=text("'UPLOADED'::document_processing_status"),
    )
    upload_source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="web_upload",
        server_default=text("'web_upload'"),
    )
    document_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    jobs: Mapped[list[IngestionJob]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    events: Mapped[list[DocumentProcessingEvent]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
