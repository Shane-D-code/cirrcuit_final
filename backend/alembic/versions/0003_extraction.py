"""Extraction results, materials, properties and evidence records.

Revision ID: 0003_extraction
Revises: 0002_ingestion
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_extraction"
down_revision: str | None = "0002_ingestion"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "CREATE TYPE extraction_status AS ENUM ('EXTRACTED', 'AMBIGUOUS', 'UNVERIFIED', 'REJECTED')"
    )
    op.execute(
        "CREATE TYPE evidence_type AS ENUM ('TEXT', 'TABLE_CELL', 'OCR_TEXT', 'SPREADSHEET_CELL', 'CSV_FIELD')"
    )
    op.execute("CREATE TYPE extraction_job_type AS ENUM ('EXTRACTION')")
    op.execute(
        "CREATE TYPE extraction_job_status AS ENUM ('QUEUED', 'RUNNING', 'COMPLETED', 'PARTIAL', 'FAILED')"
    )
    op.execute(
        "CREATE TYPE extracted_material_status AS ENUM ('EXTRACTED', 'AMBIGUOUS', 'UNVERIFIED', 'REJECTED')"
    )
    op.execute(
        "CREATE TYPE extracted_property_status AS ENUM ('EXTRACTED', 'AMBIGUOUS', 'UNVERIFIED', 'REJECTED')"
    )

    extraction_status = postgresql.ENUM(
        "EXTRACTED",
        "AMBIGUOUS",
        "UNVERIFIED",
        "REJECTED",
        name="extraction_status",
        create_type=False,
    )
    evidence_type = postgresql.ENUM(
        "TEXT",
        "TABLE_CELL",
        "OCR_TEXT",
        "SPREADSHEET_CELL",
        "CSV_FIELD",
        name="evidence_type",
        create_type=False,
    )
    extracted_material_status = postgresql.ENUM(
        "EXTRACTED",
        "AMBIGUOUS",
        "UNVERIFIED",
        "REJECTED",
        name="extracted_material_status",
        create_type=False,
    )
    extracted_property_status = postgresql.ENUM(
        "EXTRACTED",
        "AMBIGUOUS",
        "UNVERIFIED",
        "REJECTED",
        name="extracted_property_status",
        create_type=False,
    )

    op.create_table(
        "extraction_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("extractor_version", sa.String(length=64), nullable=False),
        sa.Column("extraction_version", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            extraction_status,
            server_default=sa.text("'UNVERIFIED'::extraction_status"),
            nullable=False,
        ),
        sa.Column(
            "summary",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "error_information",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.BigInteger(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_extraction_results_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_extraction_results_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["ingestion_jobs.id"],
            name="fk_extraction_results_job_id_ingestion_jobs",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_extraction_results"),
    )
    op.create_index(
        "ix_extraction_results_organisation_id",
        "extraction_results",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_results_document_id",
        "extraction_results",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_results_job_id",
        "extraction_results",
        ["job_id"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_results_status",
        "extraction_results",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_results_created_at",
        "extraction_results",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_extraction_results_doc_created_at",
        "extraction_results",
        ["document_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "evidence_records",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("extraction_result_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("evidence_type", evidence_type, nullable=False),
        sa.Column("page_number", sa.BigInteger(), nullable=True),
        sa.Column("section_heading", sa.String(length=255), nullable=True),
        sa.Column("table_identifier", sa.String(length=100), nullable=True),
        sa.Column("row_identifier", sa.String(length=100), nullable=True),
        sa.Column("column_identifier", sa.String(length=100), nullable=True),
        sa.Column("cell_reference", sa.String(length=64), nullable=True),
        sa.Column(
            "bounding_box",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("source_text", sa.Text(), nullable=True),
        sa.Column("normalized_text", sa.Text(), nullable=True),
        sa.Column("extraction_method", sa.String(length=64), nullable=True),
        sa.Column("extraction_confidence", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_evidence_records_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["industrial_documents.id"],
            name="fk_evidence_records_document_id_industrial_documents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["extraction_result_id"],
            ["extraction_results.id"],
            name="fk_evidence_records_extraction_result_id_extraction_results",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_evidence_records"),
    )
    op.create_index(
        "ix_evidence_records_organisation_id",
        "evidence_records",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_evidence_records_document_id",
        "evidence_records",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_evidence_records_extraction_result_id",
        "evidence_records",
        ["extraction_result_id"],
        unique=False,
    )
    op.create_index(
        "ix_evidence_records_evidence_type",
        "evidence_records",
        ["evidence_type"],
        unique=False,
    )
    op.create_index(
        "ix_evidence_records_doc_page",
        "evidence_records",
        ["document_id", "page_number"],
        unique=False,
    )

    op.create_table(
        "extracted_materials",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "extraction_result_id", postgresql.UUID(as_uuid=True), nullable=False
        ),
        sa.Column("material_name", sa.String(length=255), nullable=False),
        sa.Column("canonical_name", sa.String(length=255), nullable=True),
        sa.Column("material_category_candidate", sa.String(length=100), nullable=True),
        sa.Column("source_evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "extraction_status",
            extracted_material_status,
            server_default=sa.text("'UNVERIFIED'::extracted_material_status"),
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
            name="fk_extracted_materials_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["extraction_result_id"],
            ["extraction_results.id"],
            name="fk_extracted_materials_extraction_result_id_extraction_results",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_evidence_id"],
            ["evidence_records.id"],
            name="fk_extracted_materials_source_evidence_id_evidence_records",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_extracted_materials"),
    )
    op.create_index(
        "ix_extracted_materials_organisation_id",
        "extracted_materials",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_materials_extraction_result_id",
        "extracted_materials",
        ["extraction_result_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_materials_material_name",
        "extracted_materials",
        ["material_name"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_materials_canonical_name",
        "extracted_materials",
        ["canonical_name"],
        unique=False,
    )

    op.create_table(
        "extracted_properties",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("material_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("property_name", sa.String(length=255), nullable=False),
        sa.Column("canonical_property", sa.String(length=100), nullable=True),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("numeric_value", sa.Float(), nullable=True),
        sa.Column("raw_unit", sa.String(length=64), nullable=True),
        sa.Column("canonical_unit", sa.String(length=64), nullable=True),
        sa.Column("normalised_value", sa.Float(), nullable=True),
        sa.Column("measurement_basis", sa.String(length=100), nullable=True),
        sa.Column(
            "extraction_status",
            extracted_property_status,
            server_default=sa.text("'UNVERIFIED'::extracted_property_status"),
            nullable=False,
        ),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_extracted_properties_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["material_id"],
            ["extracted_materials.id"],
            name="fk_extracted_properties_material_id_extracted_materials",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["evidence_records.id"],
            name="fk_extracted_properties_evidence_id_evidence_records",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_extracted_properties"),
    )
    op.create_index(
        "ix_extracted_properties_organisation_id",
        "extracted_properties",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_properties_material_id",
        "extracted_properties",
        ["material_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_properties_property_name",
        "extracted_properties",
        ["property_name"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_properties_canonical_property",
        "extracted_properties",
        ["canonical_property"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_properties_extraction_status",
        "extracted_properties",
        ["extraction_status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("extracted_properties")
    op.drop_table("extracted_materials")
    op.drop_table("evidence_records")
    op.drop_table("extraction_results")
    op.execute("DROP TYPE IF EXISTS extracted_property_status")
    op.execute("DROP TYPE IF EXISTS extracted_material_status")
    op.execute("DROP TYPE IF EXISTS extraction_job_status")
    op.execute("DROP TYPE IF EXISTS extraction_job_type")
    op.execute("DROP TYPE IF EXISTS evidence_type")
    op.execute("DROP TYPE IF EXISTS extraction_status")
