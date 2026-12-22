"""Ingestion orchestration: job stages, extraction versions, quality findings.

Revision ID: 0004_orchestration
Revises: 0003_extraction
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy import text
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0004_orchestration"
down_revision: str | None = "0003_extraction"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add new job status values.
    op.execute("ALTER TYPE ingestion_job_status ADD VALUE IF NOT EXISTS 'RETRY_WAIT'")
    op.execute(
        "ALTER TYPE ingestion_job_status ADD VALUE IF NOT EXISTS 'CANCEL_REQUESTED'"
    )

    # Add columns to ingestion_jobs for retry/cancellation tracking.
    op.add_column(
        "ingestion_jobs",
        sa.Column(
            "retry_count", sa.Integer(), nullable=False, server_default=text("0")
        ),
    )
    op.add_column(
        "ingestion_jobs",
        sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "ingestion_jobs",
        sa.Column(
            "cancellation_requested_at", sa.DateTime(timezone=True), nullable=True
        ),
    )
    op.add_column(
        "ingestion_jobs",
        sa.Column("error_classification", sa.String(length=32), nullable=True),
    )
    op.create_index(
        "ix_ingestion_jobs_next_retry_at",
        "ingestion_jobs",
        ["next_retry_at"],
        unique=False,
    )
    op.create_index(
        "ix_ingestion_jobs_retry_count",
        "ingestion_jobs",
        ["retry_count"],
        unique=False,
    )

    # New enum for job stage status.
    op.execute(
        "CREATE TYPE job_stage_status AS ENUM "
        "('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED', 'RETRY_WAIT')"
    )
    job_stage_status = postgresql.ENUM(
        "QUEUED",
        "RUNNING",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
        "RETRY_WAIT",
        name="job_stage_status",
        create_type=False,
    )

    # job_stages: stage-level execution history for each job.
    op.create_table(
        "job_stages",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("stage_name", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            job_stage_status,
            server_default=sa.text("'QUEUED'::job_stage_status"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.BigInteger(), nullable=True),
        sa.Column(
            "attempt_number", sa.Integer(), nullable=False, server_default=text("1")
        ),
        sa.Column("error_classification", sa.String(length=32), nullable=True),
        sa.Column("error_code", sa.String(length=80), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["ingestion_jobs.id"],
            name="fk_job_stages_job_id_ingestion_jobs",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_job_stages"),
    )
    op.create_index("ix_job_stages_job_id", "job_stages", ["job_id"], unique=False)
    op.create_index(
        "ix_job_stages_stage_name", "job_stages", ["stage_name"], unique=False
    )
    op.create_index("ix_job_stages_status", "job_stages", ["status"], unique=False)
    op.create_index(
        "ix_job_stages_job_stage",
        "job_stages",
        ["job_id", "stage_name"],
        unique=False,
    )

    # extraction_versions: immutable versioned extraction records.
    op.create_table(
        "extraction_versions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "extraction_result_id", postgresql.UUID(as_uuid=True), nullable=False
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("pipeline_version", sa.String(length=64), nullable=False),
        sa.Column(
            "extractor_versions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=text("'{}'::jsonb"),
        ),
        sa.Column("ocr_engine", sa.String(length=64), nullable=True),
        sa.Column("ocr_engine_version", sa.String(length=64), nullable=True),
        sa.Column("config_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("triggered_by", sa.String(length=64), nullable=True),
        sa.Column("triggered_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "creation_timestamp",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=text("false")
        ),
        sa.Column(
            "extraction_status",
            sa.String(length=32),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["extraction_result_id"],
            ["extraction_results.id"],
            name="fk_extraction_versions_result_id_extraction_results",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_extraction_versions_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_extraction_versions_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["ingestion_jobs.id"],
            name="fk_extraction_versions_job_id_ingestion_jobs",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_extraction_versions"),
    )
    op.create_index(
        "ix_extraction_versions_result_id",
        "extraction_versions",
        ["extraction_result_id"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_versions_document_id",
        "extraction_versions",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_versions_organisation_id",
        "extraction_versions",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_versions_active",
        "extraction_versions",
        ["document_id", "is_active"],
        unique=False,
    )

    # quality_findings: scientific quality gate findings per extraction result.
    op.create_table(
        "quality_findings",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "extraction_result_id", postgresql.UUID(as_uuid=True), nullable=False
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("finding_code", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "related_evidence_ids",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
            server_default=text("'{}'"),
        ),
        sa.Column(
            "related_property_ids",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
            server_default=text("'{}'"),
        ),
        sa.Column(
            "blocks_downstream_use",
            sa.Boolean(),
            nullable=False,
            server_default=text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["extraction_result_id"],
            ["extraction_results.id"],
            name="fk_quality_findings_result_id_extraction_results",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_quality_findings_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_quality_findings_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_quality_findings"),
    )
    op.create_index(
        "ix_quality_findings_result_id",
        "quality_findings",
        ["extraction_result_id"],
        unique=False,
    )
    op.create_index(
        "ix_quality_findings_document_id",
        "quality_findings",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_quality_findings_severity",
        "quality_findings",
        ["severity"],
        unique=False,
    )
    op.create_index(
        "ix_quality_findings_blocks_downstream",
        "quality_findings",
        ["blocks_downstream_use"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("quality_findings")
    op.drop_table("extraction_versions")
    op.drop_index("ix_job_stages_job_stage", table_name="job_stages")
    op.drop_index("ix_job_stages_status", table_name="job_stages")
    op.drop_index("ix_job_stages_stage_name", table_name="job_stages")
    op.drop_index("ix_job_stages_job_id", table_name="job_stages")
    op.drop_table("job_stages")
    op.execute("DROP TYPE IF EXISTS job_stage_status")
    op.drop_index("ix_ingestion_jobs_retry_count", table_name="ingestion_jobs")
    op.drop_index("ix_ingestion_jobs_next_retry_at", table_name="ingestion_jobs")
    op.drop_column("ingestion_jobs", "error_classification")
    op.drop_column("ingestion_jobs", "cancellation_requested_at")
    op.drop_column("ingestion_jobs", "next_retry_at")
    op.drop_column("ingestion_jobs", "retry_count")
