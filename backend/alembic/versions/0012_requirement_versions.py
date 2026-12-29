"""Application requirement versions for reproducible assessments.

Revision ID: 0012_requirement_versions
Revises: 0011_material_aliases
Create Date: 2026-12-27 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0012_requirement_versions"
down_revision: str | None = "0011_material_aliases"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "application_requirement_versions",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("requirement_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "version_number", sa.Integer(), nullable=False, server_default=sa.text("1")
        ),
        sa.Column("snapshot_data", sa.JSON(), nullable=True),
        sa.Column("changed_by_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("change_reason", sa.Text(), nullable=True),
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
            ["changed_by_user_id"],
            ["users.id"],
            name=op.f("fk_application_requirement_versions_changed_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["requirement_id"],
            ["application_requirements.id"],
            name=op.f(
                "fk_application_requirement_versions_requirement_id_application_requirements"
            ),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_application_requirement_versions")),
    )
    op.create_index(
        op.f("ix_application_requirement_versions_requirement_id"),
        "application_requirement_versions",
        ["requirement_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_application_requirement_versions_requirement_id"),
        table_name="application_requirement_versions",
    )
    op.drop_table("application_requirement_versions")
