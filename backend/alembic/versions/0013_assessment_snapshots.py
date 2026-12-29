"""Assessment snapshots for reproducible historical assessments.

Revision ID: 0013_assessment_snapshots
Revises: 0012_requirement_versions
Create Date: 2026-12-27 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0013_assessment_snapshots"
down_revision: str | None = "0012_requirement_versions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "assessment_snapshots",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("suitability_assessment_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("organisation_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_name", sa.String(length=255), nullable=False),
        sa.Column(
            "snapshot_version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column("snapshot_data", sa.JSON(), nullable=True),
        sa.Column("created_by_user_id", sa.UUID(as_uuid=True), nullable=True),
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
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_assessment_snapshots_created_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name=op.f("fk_assessment_snapshots_organisation_id_organisations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["suitability_assessment_id"],
            ["material_application_suitability.id"],
            name=op.f(
                "fk_assessment_snapshots_suitability_assessment_id_material_application_suitability"
            ),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assessment_snapshots")),
    )
    op.create_index(
        op.f("ix_assessment_snapshots_organisation_id"),
        "assessment_snapshots",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_assessment_snapshots_suitability_assessment_id"),
        "assessment_snapshots",
        ["suitability_assessment_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_assessment_snapshots_suitability_assessment_id"),
        table_name="assessment_snapshots",
    )
    op.drop_index(
        op.f("ix_assessment_snapshots_organisation_id"),
        table_name="assessment_snapshots",
    )
    op.drop_table("assessment_snapshots")
