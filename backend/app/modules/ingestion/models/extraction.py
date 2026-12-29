from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.ingestion.models.job import IngestionJob


class ExtractionStatus(StrEnum):
    EXTRACTED = "EXTRACTED"
    AMBIGUOUS = "AMBIGUOUS"
    UNVERIFIED = "UNVERIFIED"
    REJECTED = "REJECTED"


class EvidenceType(StrEnum):
    TEXT = "TEXT"
    TABLE_CELL = "TABLE_CELL"
    OCR_TEXT = "OCR_TEXT"
    SPREADSHEET_CELL = "SPREADSHEET_CELL"
    CSV_FIELD = "CSV_FIELD"


class ExtractionJobType(StrEnum):
    EXTRACTION = "EXTRACTION"


class ExtractionJobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"


def _enum_values(enum_class: type[StrEnum]) -> list[str]:
    return [member.value for member in enum_class]


class ExtractionResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One extraction run against a document. Results are versioned, never overwritten."""

    __tablename__ = "extraction_results"
    __table_args__ = (
        Index("ix_extraction_results_organisation_id", "organisation_id"),
        Index("ix_extraction_results_document_id", "document_id"),
        Index("ix_extraction_results_job_id", "job_id"),
        Index("ix_extraction_results_status", "status"),
        Index("ix_extraction_results_created_at", "created_at"),
        Index(
            "ix_extraction_results_doc_created_at",
            "document_id",
            "created_at",
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ingestion_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    extractor_version: Mapped[str] = mapped_column(String(64), nullable=False)
    extraction_version: Mapped[str] = mapped_column(String(64), nullable=False)
    review_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'pending'"),
    )
    status: Mapped[ExtractionStatus] = mapped_column(
        Enum(
            ExtractionStatus,
            name="extraction_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=ExtractionStatus.UNVERIFIED,
        server_default=text("'UNVERIFIED'::extraction_status"),
    )
    summary: Mapped[dict[str, Any]] = mapped_column(
        "summary",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    error_information: Mapped[dict[str, Any] | None] = mapped_column(
        "error_information",
        JSONB,
        nullable=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    materials: Mapped[list[ExtractedMaterial]] = relationship(
        back_populates="extraction_result",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    if TYPE_CHECKING:
        from app.modules.ingestion.models.document import IndustrialDocument
        from app.modules.ingestion.models.job import IngestionJob

    document: Mapped[IndustrialDocument] = relationship()
    job: Mapped[IngestionJob | None] = relationship()


class ExtractedMaterial(Base, UUIDPrimaryKeyMixin):
    """A material candidate identified in a document."""

    __tablename__ = "extracted_materials"
    __table_args__ = (
        Index("ix_extracted_materials_organisation_id", "organisation_id"),
        Index("ix_extracted_materials_extraction_result_id", "extraction_result_id"),
        Index("ix_extracted_materials_material_name", "material_name"),
        Index("ix_extracted_materials_canonical_name", "canonical_name"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    extraction_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    material_name: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    material_category_candidate: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    source_evidence_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("evidence_records.id", ondelete="SET NULL"),
        nullable=True,
    )
    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        Enum(
            ExtractionStatus,
            name="extracted_material_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=ExtractionStatus.UNVERIFIED,
        server_default=text("'UNVERIFIED'::extracted_material_status"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    extraction_result: Mapped[ExtractionResult] = relationship(
        back_populates="materials"
    )
    properties: Mapped[list[ExtractedProperty]] = relationship(
        back_populates="material",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    source_evidence: Mapped[EvidenceRecord | None] = relationship(
        foreign_keys=[source_evidence_id]
    )


class ExtractedProperty(Base, UUIDPrimaryKeyMixin):
    """A single extracted measurement or observation."""

    __tablename__ = "extracted_properties"
    __table_args__ = (
        Index("ix_extracted_properties_organisation_id", "organisation_id"),
        Index("ix_extracted_properties_material_id", "material_id"),
        Index("ix_extracted_properties_property_name", "property_name"),
        Index("ix_extracted_properties_canonical_property", "canonical_property"),
        Index("ix_extracted_properties_extraction_status", "extraction_status"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    material_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extracted_materials.id", ondelete="CASCADE"),
        nullable=False,
    )
    property_name: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_property: Mapped[str | None] = mapped_column(String(100), nullable=True)
    raw_value: Mapped[str] = mapped_column(Text, nullable=False)
    numeric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    canonical_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    normalised_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    measurement_basis: Mapped[str | None] = mapped_column(String(100), nullable=True)
    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        Enum(
            ExtractionStatus,
            name="extracted_property_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=ExtractionStatus.UNVERIFIED,
        server_default=text("'UNVERIFIED'::extracted_property_status"),
    )
    model_revision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    check_results: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    evidence_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("evidence_records.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    material: Mapped[ExtractedMaterial] = relationship(back_populates="properties")
    evidence: Mapped[EvidenceRecord | None] = relationship(foreign_keys=[evidence_id])


class EvidenceRecord(Base, UUIDPrimaryKeyMixin):
    """Provenance evidence for an extracted property or material."""

    __tablename__ = "evidence_records"
    __table_args__ = (
        Index("ix_evidence_records_organisation_id", "organisation_id"),
        Index("ix_evidence_records_document_id", "document_id"),
        Index("ix_evidence_records_extraction_result_id", "extraction_result_id"),
        Index("ix_evidence_records_evidence_type", "evidence_type"),
        Index(
            "ix_evidence_records_doc_page",
            "document_id",
            "page_number",
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    extraction_result_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_results.id", ondelete="SET NULL"),
        nullable=True,
    )
    evidence_type: Mapped[EvidenceType] = mapped_column(
        Enum(
            EvidenceType,
            name="evidence_type",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
    )
    page_number: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    section_heading: Mapped[str | None] = mapped_column(String(255), nullable=True)
    table_identifier: Mapped[str | None] = mapped_column(String(100), nullable=True)
    row_identifier: Mapped[str | None] = mapped_column(String(100), nullable=True)
    column_identifier: Mapped[str | None] = mapped_column(String(100), nullable=True)
    cell_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bounding_box: Mapped[dict[str, Any] | None] = mapped_column(
        "bounding_box",
        JSONB,
        nullable=True,
    )
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    normalized_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    extraction_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extraction_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    extraction_result: Mapped[ExtractionResult | None] = relationship()


class JobStageStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    RETRY_WAIT = "RETRY_WAIT"


class JobStage(Base, UUIDPrimaryKeyMixin):
    """Stage-level execution history for a single ingestion job."""

    __tablename__ = "job_stages"
    __table_args__ = (
        Index("ix_job_stages_job_id", "job_id"),
        Index("ix_job_stages_stage_name", "stage_name"),
        Index("ix_job_stages_status", "status"),
        Index("ix_job_stages_job_stage", "job_id", "stage_name"),
    )

    job_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ingestion_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    stage_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[JobStageStatus] = mapped_column(
        Enum(
            JobStageStatus,
            name="job_stage_status",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
        default=JobStageStatus.QUEUED,
        server_default=text("'QUEUED'::job_stage_status"),
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    attempt_number: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    error_classification: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    job: Mapped[IngestionJob] = relationship(back_populates="stages")


class ExtractionVersion(Base, UUIDPrimaryKeyMixin):
    """An immutable, versioned extraction record for a document.

    Reprocessing a document creates a new version; previous versions are
    never overwritten so that scientific provenance is preserved.
    """

    __tablename__ = "extraction_versions"
    __table_args__ = (
        Index("ix_extraction_versions_result_id", "extraction_result_id"),
        Index("ix_extraction_versions_document_id", "document_id"),
        Index("ix_extraction_versions_organisation_id", "organisation_id"),
        Index("ix_extraction_versions_active", "document_id", "is_active"),
    )

    extraction_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("ingestion_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    pipeline_version: Mapped[str] = mapped_column(String(64), nullable=False)
    extractor_versions: Mapped[dict[str, Any]] = mapped_column(
        "extractor_versions",
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    ocr_engine: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ocr_engine_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    config_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    triggered_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    triggered_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    creation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    extraction_status: Mapped[str] = mapped_column(String(32), nullable=False)

    extraction_result: Mapped[ExtractionResult | None] = relationship()


class QualityFindingSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class QualityFinding(Base, UUIDPrimaryKeyMixin):
    """A scientific quality gate finding for an extraction result."""

    __tablename__ = "quality_findings"
    __table_args__ = (
        Index("ix_quality_findings_result_id", "extraction_result_id"),
        Index("ix_quality_findings_document_id", "document_id"),
        Index("ix_quality_findings_severity", "severity"),
        Index("ix_quality_findings_blocks_downstream", "blocks_downstream_use"),
    )

    extraction_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("extraction_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    finding_code: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[QualityFindingSeverity] = mapped_column(
        Enum(
            QualityFindingSeverity,
            name="quality_finding_severity",
            native_enum=True,
            values_callable=_enum_values,
        ),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    related_evidence_ids: Mapped[list[UUID]] = mapped_column(
        "related_evidence_ids",
        postgresql.ARRAY(PG_UUID(as_uuid=True)),
        nullable=False,
        default=list,
        server_default=text("'{}'"),
    )
    related_property_ids: Mapped[list[UUID]] = mapped_column(
        "related_property_ids",
        postgresql.ARRAY(PG_UUID(as_uuid=True)),
        nullable=False,
        default=list,
        server_default=text("'{}'"),
    )
    blocks_downstream_use: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )


class QualityFindingOutcome(StrEnum):
    PASS = "PASS"
    PASS_WITH_WARNINGS = "PASS_WITH_WARNINGS"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    FAIL = "FAIL"
