"""Extend material_aliases with organisation scoping and verification.

The material_aliases table was created by migration 0005_material_ontology
without organisation scoping or verification fields. This migration adds
the columns needed for tenant-scoped alias management and verification
workflow.

Revision ID: 0011_material_aliases
Revises: 0010_reporting
Create Date: 2026-12-27 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0011_material_aliases"
down_revision: str | None = "0010_reporting"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add new columns for organisation scoping and verification.
    op.add_column(
        "material_aliases",
        sa.Column("description", sa.Text(), nullable=True),
    )
    op.add_column(
        "material_aliases",
        sa.Column("source_reference", sa.String(length=512), nullable=True),
    )
    op.add_column(
        "material_aliases",
        sa.Column("organisation_id", sa.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "material_aliases",
        sa.Column(
            "is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
    )
    op.add_column(
        "material_aliases",
        sa.Column("verified_by_user_id", sa.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "material_aliases",
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Change alias_type from VARCHAR(100) to VARCHAR(64).
    op.alter_column(
        "material_aliases",
        "alias_type",
        existing_type=sa.VARCHAR(length=100),
        type_=sa.String(length=64),
        existing_nullable=False,
        existing_server_default=sa.text("'SYNONYM'"),
    )

    # Drop old unique constraint and foreign key.
    op.drop_constraint(
        "uq_material_aliases_concept_alias",
        "material_aliases",
        type_="unique",
    )
    op.drop_constraint(
        "fk_ma_er",
        "material_aliases",
        type_="foreignkey",
    )

    # Drop old indexes.
    op.drop_index("ix_material_aliases_alias_name", table_name="material_aliases")
    op.drop_index("ix_material_aliases_normalised_alias", table_name="material_aliases")

    # Add new foreign keys.
    op.create_foreign_key(
        op.f("fk_material_aliases_organisation_id_organisations"),
        "material_aliases",
        "organisations",
        ["organisation_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        op.f("fk_material_aliases_verified_by_user_id_users"),
        "material_aliases",
        "users",
        ["verified_by_user_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Add new unique constraint with organisation_id.
    op.create_unique_constraint(
        op.f("uq_material_aliases_concept_alias_org"),
        "material_aliases",
        ["material_concept_id", "alias_name", "organisation_id"],
    )

    # Add new indexes (ix_material_aliases_material_concept_id already
    # exists from migration 0005).
    op.create_index(
        op.f("ix_material_aliases_organisation_id"),
        "material_aliases",
        ["organisation_id"],
        unique=False,
    )


def downgrade() -> None:
    # Drop new indexes and constraints (ix_material_aliases_material_concept_id
    # was created by migration 0005, not by this migration).
    op.drop_index(
        op.f("ix_material_aliases_organisation_id"), table_name="material_aliases"
    )
    op.drop_constraint(
        op.f("uq_material_aliases_concept_alias_org"),
        "material_aliases",
        type_="unique",
    )
    op.drop_constraint(
        op.f("fk_material_aliases_verified_by_user_id_users"),
        "material_aliases",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_material_aliases_organisation_id_organisations"),
        "material_aliases",
        type_="foreignkey",
    )

    # Restore old foreign key and unique constraint.
    op.create_foreign_key(
        "fk_ma_er",
        "material_aliases",
        "evidence_records",
        ["evidence_reference"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_material_aliases_concept_alias",
        "material_aliases",
        ["material_concept_id", "alias_name"],
    )

    # Restore old indexes (ix_material_aliases_material_concept_id was
    # created by migration 0005, not by this migration).
    op.create_index(
        "ix_material_aliases_normalised_alias",
        "material_aliases",
        ["normalised_alias"],
        unique=False,
    )
    op.create_index(
        "ix_material_aliases_alias_name",
        "material_aliases",
        ["alias_name"],
        unique=False,
    )

    # Restore alias_type to VARCHAR(100).
    op.alter_column(
        "material_aliases",
        "alias_type",
        existing_type=sa.String(length=64),
        type_=sa.VARCHAR(length=100),
        existing_nullable=False,
        existing_server_default=sa.text("'SYNONYM'"),
    )

    # Drop new columns.
    op.drop_column("material_aliases", "verified_at")
    op.drop_column("material_aliases", "verified_by_user_id")
    op.drop_column("material_aliases", "is_verified")
    op.drop_column("material_aliases", "organisation_id")
    op.drop_column("material_aliases", "source_reference")
    op.drop_column("material_aliases", "description")
