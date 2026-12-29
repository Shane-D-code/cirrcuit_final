"""Standards intelligence: standards, editions and clauses.

Revision ID: 0009_standards_intelligence
Revises: 76b2c90c90b0
Create Date: 2026-12-26 16:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0009_standards_intelligence"
down_revision: str | None = "76b2c90c90b0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

GOVERNANCE_STATES = (
    "DRAFT",
    "UNDER_REVIEW",
    "VERIFIED",
    "PUBLISHED",
    "SUPERSEDED",
    "WITHDRAWN",
)
VERIFICATION_STATUSES = ("unverified", "verified")


def upgrade() -> None:
    # ### standards registry ###
    op.create_table(
        "standards",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("standard_id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("publisher", sa.String(length=255), nullable=True),
        sa.Column("jurisdiction", sa.String(length=100), nullable=True),
        sa.Column("industry", sa.String(length=100), nullable=True),
        sa.Column("material_category", sa.String(length=100), nullable=True),
        sa.Column("application_category", sa.String(length=100), nullable=True),
        sa.Column("source_reference", sa.Text(), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'unverified'"),
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'DRAFT'"),
        ),
        sa.Column(
            "is_global_reference",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column("organisation_id", sa.UUID(as_uuid=True), nullable=True),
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
            ["organisation_id"],
            ["organisations.id"],
            name=op.f("fk_standards_organisation_id_organisations"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_standards")),
        sa.UniqueConstraint("standard_id", name=op.f("uq_standards_standard_id")),
    )
    op.create_index(
        op.f("ix_standards_organisation_id"),
        "standards",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(op.f("ix_standards_status"), "standards", ["status"], unique=False)
    op.create_index(
        op.f("ix_standards_verification_status"),
        "standards",
        ["verification_status"],
        unique=False,
    )

    # ### standard editions ###
    op.create_table(
        "standard_editions",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("standard_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("edition", sa.String(length=64), nullable=False),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("withdrawal_date", sa.Date(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'DRAFT'"),
        ),
        sa.Column("supersedes_edition_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("source_reference", sa.Text(), nullable=True),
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
            ["standard_id"],
            ["standards.id"],
            name=op.f("fk_standard_editions_standard_id_standards"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["supersedes_edition_id"],
            ["standard_editions.id"],
            name=op.f("fk_standard_editions_supersedes_edition_id_standard_editions"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_standard_editions")),
    )
    op.create_index(
        op.f("ix_standard_editions_standard_id"),
        "standard_editions",
        ["standard_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_standard_editions_status"),
        "standard_editions",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_standard_editions_supersedes_edition_id"),
        "standard_editions",
        ["supersedes_edition_id"],
        unique=False,
    )

    # ### standard clauses ###
    op.create_table(
        "standard_clauses",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("edition_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("clause_number", sa.String(length=64), nullable=False),
        sa.Column("subclause_number", sa.String(length=64), nullable=True),
        sa.Column("clause_title", sa.String(length=255), nullable=True),
        sa.Column("requirement_id", sa.String(length=64), nullable=True),
        sa.Column("requirement_description", sa.Text(), nullable=True),
        sa.Column("applicable_material", sa.String(length=100), nullable=True),
        sa.Column("applicable_application", sa.String(length=100), nullable=True),
        sa.Column("required_property_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("unit", sa.String(length=64), nullable=True),
        sa.Column("min_value", sa.Float(), nullable=True),
        sa.Column("max_value", sa.Float(), nullable=True),
        sa.Column("test_method", sa.String(length=255), nullable=True),
        sa.Column("test_conditions", sa.Text(), nullable=True),
        sa.Column("applicability", sa.Text(), nullable=True),
        sa.Column("source_reference", sa.Text(), nullable=True),
        sa.Column(
            "verification_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'unverified'"),
        ),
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
            ["edition_id"],
            ["standard_editions.id"],
            name=op.f("fk_standard_clauses_edition_id_standard_editions"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["required_property_id"],
            ["material_property_definitions.id"],
            name=op.f(
                "fk_standard_clauses_required_property_id_material_property_definitions"
            ),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_standard_clauses")),
    )
    op.create_index(
        op.f("ix_standard_clauses_edition_id"),
        "standard_clauses",
        ["edition_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_standard_clauses_required_property_id"),
        "standard_clauses",
        ["required_property_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_standard_clauses_verification_status"),
        "standard_clauses",
        ["verification_status"],
        unique=False,
    )

    # ### link application requirements to clauses ###
    with op.batch_alter_table("application_requirements", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("standard_clause_id", sa.UUID(as_uuid=True), nullable=True)
        )
        batch_op.create_index(
            op.f("ix_application_requirements_standard_clause_id"),
            ["standard_clause_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            op.f("fk_application_requirements_standard_clause_id_standard_clauses"),
            "standard_clauses",
            ["standard_clause_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("application_requirements", schema=None) as batch_op:
        batch_op.drop_constraint(
            op.f("fk_application_requirements_standard_clause_id_standard_clauses"),
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_application_requirements_standard_clause_id"))
        batch_op.drop_column("standard_clause_id")

    op.drop_index(
        op.f("ix_standard_clauses_verification_status"), table_name="standard_clauses"
    )
    op.drop_index(
        op.f("ix_standard_clauses_required_property_id"), table_name="standard_clauses"
    )
    op.drop_index(op.f("ix_standard_clauses_edition_id"), table_name="standard_clauses")
    op.drop_table("standard_clauses")

    op.drop_index(
        op.f("ix_standard_editions_supersedes_edition_id"),
        table_name="standard_editions",
    )
    op.drop_index(op.f("ix_standard_editions_status"), table_name="standard_editions")
    op.drop_index(
        op.f("ix_standard_editions_standard_id"), table_name="standard_editions"
    )
    op.drop_table("standard_editions")

    op.drop_index(op.f("ix_standards_verification_status"), table_name="standards")
    op.drop_index(op.f("ix_standards_status"), table_name="standards")
    op.drop_index(op.f("ix_standards_organisation_id"), table_name="standards")
    op.drop_table("standards")
