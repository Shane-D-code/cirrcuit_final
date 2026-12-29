"""Reporting: assessment reports for reproducible PDF export.

Revision ID: 0010_reporting
Revises: 0009_standards_intelligence
Create Date: 2026-12-26 17:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010_reporting"
down_revision: str | None = "0009_standards_intelligence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

REPORT_STATUSES = ("PENDING", "GENERATED", "FAILED")


def upgrade() -> None:
    op.create_table(
        "assessment_reports",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("material_profile_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("suitability_assessment_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("organisation_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "report_version", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'PENDING'"),
        ),
        sa.Column("storage_key", sa.String(length=512), nullable=True),
        sa.Column("sha256_checksum", sa.String(length=64), nullable=True),
        sa.Column("input_snapshot", sa.JSON(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("generated_by_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["industrial_applications.id"],
            name=op.f("fk_assessment_reports_application_id_industrial_applications"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["material_profile_id"],
            ["material_profiles.id"],
            name=op.f("fk_assessment_reports_material_profile_id_material_profiles"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name=op.f("fk_assessment_reports_organisation_id_organisations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["suitability_assessment_id"],
            ["material_application_suitability.id"],
            name=op.f(
                "fk_assessment_reports_suitability_assessment_id_material_application_suitability"
            ),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["generated_by_user_id"],
            ["users.id"],
            name=op.f("fk_assessment_reports_generated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assessment_reports")),
    )
    op.create_index(
        op.f("ix_assessment_reports_application_id"),
        "assessment_reports",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_assessment_reports_material_profile_id"),
        "assessment_reports",
        ["material_profile_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_assessment_reports_organisation_id"),
        "assessment_reports",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_assessment_reports_status"),
        "assessment_reports",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_assessment_reports_status"), table_name="assessment_reports")
    op.drop_index(
        op.f("ix_assessment_reports_organisation_id"), table_name="assessment_reports"
    )
    op.drop_index(
        op.f("ix_assessment_reports_material_profile_id"),
        table_name="assessment_reports",
    )
    op.drop_index(
        op.f("ix_assessment_reports_application_id"), table_name="assessment_reports"
    )
    op.drop_table("assessment_reports")
