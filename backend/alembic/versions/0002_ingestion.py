"""Industrial material ontology, extraction evidence, and job processing events.

Revision ID: 0002_ingestion
Revises: 0001_initial
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_ingestion"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Create enum types
    op.execute("CREATE TYPE document_format AS ENUM ('PDF', 'DOCX', 'XLSX', 'CSV')")
    op.execute("CREATE TYPE document_status AS ENUM ('ACTIVE', 'ARCHIVED', 'DELETED')")
    op.execute(
        "CREATE TYPE document_processing_status AS ENUM "
        "('UPLOADED', 'QUEUED', 'PROCESSING', 'COMPLETED', 'PARTIAL', 'FAILED')"
    )
    op.execute("CREATE TYPE ingestion_job_type AS ENUM ('INGESTION')")
    op.execute(
        "CREATE TYPE ingestion_job_status AS ENUM "
        "('QUEUED', 'RUNNING', 'COMPLETED', 'PARTIAL', 'FAILED', 'CANCELLED')"
    )

    document_format = postgresql.ENUM(
        "PDF", "DOCX", "XLSX", "CSV", name="document_format", create_type=False
    )
    document_status = postgresql.ENUM(
        "ACTIVE", "ARCHIVED", "DELETED", name="document_status", create_type=False
    )
    processing_status = postgresql.ENUM(
        "UPLOADED",
        "QUEUED",
        "PROCESSING",
        "COMPLETED",
        "PARTIAL",
        "FAILED",
        name="document_processing_status",
        create_type=False,
    )
    job_type = postgresql.ENUM(
        "INGESTION", name="ingestion_job_type", create_type=False
    )
    job_status = postgresql.ENUM(
        "QUEUED",
        "RUNNING",
        "COMPLETED",
        "PARTIAL",
        "FAILED",
        "CANCELLED",
        name="ingestion_job_status",
        create_type=False,
    )

    op.create_table(
        "industrial_documents",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=128), nullable=False),
        sa.Column("detected_format", document_format, nullable=False),
        sa.Column("file_extension", sa.String(length=16), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            document_status,
            server_default=sa.text("'ACTIVE'::document_status"),
            nullable=False,
        ),
        sa.Column(
            "processing_status",
            processing_status,
            server_default=sa.text("'UPLOADED'::document_processing_status"),
            nullable=False,
        ),
        sa.Column(
            "upload_source",
            sa.String(length=50),
            server_default=sa.text("'web_upload'"),
            nullable=False,
        ),
        sa.Column("document_category", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "length(sha256_checksum) = 64",
            name="ck_industrial_documents_sha256_checksum_length",
        ),
        sa.CheckConstraint(
            "file_size_bytes >= 0",
            name="ck_industrial_documents_file_size_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_industrial_documents_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"],
            ["users.id"],
            name="fk_industrial_documents_uploaded_by_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_industrial_documents"),
        sa.UniqueConstraint("storage_key", name="uq_industrial_documents_storage_key"),
    )
    op.create_index(
        "ix_industrial_documents_organisation_id",
        "industrial_documents",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_documents_created_at",
        "industrial_documents",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_documents_sha256_checksum",
        "industrial_documents",
        ["sha256_checksum"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_documents_processing_status",
        "industrial_documents",
        ["processing_status"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_documents_status",
        "industrial_documents",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_documents_org_checksum",
        "industrial_documents",
        ["organisation_id", "sha256_checksum"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_documents_org_created_at",
        "industrial_documents",
        ["organisation_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "uq_industrial_documents_org_sha_active",
        "industrial_documents",
        ["organisation_id", "sha256_checksum"],
        unique=True,
        postgresql_where=sa.text("status <> 'DELETED'"),
    )

    op.create_table(
        "ingestion_jobs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "job_type",
            job_type,
            server_default=sa.text("'INGESTION'::ingestion_job_type"),
            nullable=False,
        ),
        sa.Column(
            "status",
            job_status,
            server_default=sa.text("'QUEUED'::ingestion_job_status"),
            nullable=False,
        ),
        sa.Column(
            "progress_percentage",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("current_stage", sa.String(length=64), nullable=True),
        sa.Column(
            "attempt_count", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column(
            "max_attempts", sa.Integer(), server_default=sa.text("3"), nullable=False
        ),
        sa.Column("error_code", sa.String(length=80), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "progress_percentage >= 0 AND progress_percentage <= 100",
            name="ck_ingestion_jobs_progress_range",
        ),
        sa.CheckConstraint(
            "attempt_count >= 0",
            name="ck_ingestion_jobs_attempt_count_non_negative",
        ),
        sa.CheckConstraint(
            "max_attempts >= 1",
            name="ck_ingestion_jobs_max_attempts_positive",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_ingestion_jobs_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_ingestion_jobs_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ingestion_jobs"),
    )
    op.create_index(
        "ix_ingestion_jobs_organisation_id",
        "ingestion_jobs",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_jobs_document_id",
        "ingestion_jobs",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_jobs_status",
        "ingestion_jobs",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_jobs_org_status",
        "ingestion_jobs",
        ["organisation_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_jobs_created_at",
        "ingestion_jobs",
        ["created_at"],
        unique=False,
    )

    op.create_table(
        "document_processing_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("stage", sa.String(length=64), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_document_processing_events_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_document_processing_events_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["ingestion_jobs.id"],
            name="fk_document_processing_events_job_id_ingestion_jobs",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document_processing_events"),
    )
    op.create_index(
        "ix_document_processing_events_organisation_id",
        "document_processing_events",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_document_processing_events_document_id",
        "document_processing_events",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_document_processing_events_job_id",
        "document_processing_events",
        ["job_id"],
        unique=False,
    )
    op.create_index(
        "ix_document_processing_events_doc_created_at",
        "document_processing_events",
        ["document_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("document_processing_events")
    op.drop_table("ingestion_jobs")
    op.drop_table("industrial_documents")
    op.execute("DROP TYPE IF EXISTS ingestion_job_status")
    op.execute("DROP TYPE IF EXISTS ingestion_job_type")
    op.execute("DROP TYPE IF EXISTS document_processing_status")
    op.execute("DROP TYPE IF EXISTS document_status")
    op.execute("DROP TYPE IF EXISTS document_format")
