"""Batch 03 Prompt 02: Scientific material profiles, property observations, and comparability.

Revision ID: 0006_batch03_prompt02
Revises: 0005_material_ontology
Create Date: 2026-12-25 00:01:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0006_batch03_prompt02"
down_revision: str | None = "0005_material_ontology"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # measurement_conditions table
    op.create_table(
        "measurement_conditions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "material_property_observation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("temperature_celsius", sa.Float(), nullable=True),
        sa.Column("pressure_pa", sa.Float(), nullable=True),
        sa.Column("moisture_basis", sa.String(length=50), nullable=True),
        sa.Column("dry_wet_basis", sa.String(length=10), nullable=True),
        sa.Column("sample_preparation", sa.Text(), nullable=True),
        sa.Column("particle_size_fraction", sa.String(length=100), nullable=True),
        sa.Column("test_method", sa.String(length=255), nullable=True),
        sa.Column("testing_standard", sa.String(length=255), nullable=True),
        sa.Column("instrument_or_laboratory", sa.String(length=255), nullable=True),
        sa.Column("measurement_duration_minutes", sa.Integer(), nullable=True),
        sa.Column("environmental_conditions", sa.Text(), nullable=True),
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
            ["material_property_observation_id"],
            ["material_property_observations.id"],
            name="fk_mc_mpo",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_measurement_conditions"),
    )
    op.create_index(
        "ix_mc_mpo",
        "measurement_conditions",
        ["material_property_observation_id"],
        unique=False,
    )
    op.create_index(
        "ix_mc_temp",
        "measurement_conditions",
        ["temperature_celsius"],
        unique=False,
    )
    op.create_index(
        "ix_mc_pressure",
        "measurement_conditions",
        ["pressure_pa"],
        unique=False,
    )

    # observation_versions table for audit trail of measurement corrections
    op.create_table(
        "observation_versions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("observation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("numeric_value", sa.Float(), nullable=True),
        sa.Column("raw_unit", sa.String(length=64), nullable=True),
        sa.Column("canonical_unit", sa.String(length=64), nullable=True),
        sa.Column("measurement_basis", sa.String(length=255), nullable=True),
        sa.Column("measurement_method", sa.String(length=255), nullable=True),
        sa.Column("test_standard", sa.String(length=255), nullable=True),
        sa.Column("sample_identifier", sa.String(length=255), nullable=True),
        sa.Column("sample_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("measurement_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_type", sa.String(length=100), nullable=True),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "extraction_version_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column("organisation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("facility_reference", sa.String(length=255), nullable=True),
        sa.Column("review_status", sa.String(length=64), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("corrected_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["material_property_observations.id"],
            name="fk_ov_mpo",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["evidence_records.id"],
            name="fk_ov_er",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["extraction_version_id"],
            ["extraction_versions.id"],
            name="fk_ov_ev",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_ov_o",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["corrected_by_user_id"],
            ["users.id"],
            name="fk_ov_cb",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_observation_versions"),
    )
    op.create_index(
        "ov_obs",
        "observation_versions",
        ["observation_id"],
        unique=False,
    )
    op.create_index(
        "ov_ver",
        "observation_versions",
        ["version_number"],
        unique=False,
    )
    op.create_index(
        "ov_created",
        "observation_versions",
        ["created_at"],
        unique=False,
    )

    # Reconcile material_property_observations with the scientific observation model.
    # 0005 used legacy column names and lacked qualitative and supersession fields.
    op.alter_column(
        "material_property_observations",
        "evidence_id",
        new_column_name="evidence_record_id",
    )
    op.alter_column(
        "material_property_observations",
        "review_status",
        new_column_name="observation_status",
    )
    op.add_column(
        "material_property_observations",
        sa.Column("text_value", sa.Text(), nullable=True),
    )
    op.add_column(
        "material_property_observations",
        sa.Column("boolean_value", sa.Boolean(), nullable=True),
    )
    op.add_column(
        "material_property_observations",
        sa.Column(
            "is_superseded",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "material_property_observations",
        sa.Column(
            "superseded_by_version_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.add_column(
        "material_property_observations",
        sa.Column(
            "measurement_condition_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_mpo_mcid",
        "material_property_observations",
        ["measurement_condition_id"],
        unique=False,
    )
    op.create_index(
        "ix_mpo_sbv",
        "material_property_observations",
        ["superseded_by_version_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_mpo_mcid",
        "material_property_observations",
        "measurement_conditions",
        ["measurement_condition_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_mpo_sbv",
        "material_property_observations",
        "observation_versions",
        ["superseded_by_version_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Update material_profiles table comments
    op.execute(
        "COMMENT ON TABLE material_profiles IS 'Batch 03 Prompt 02: Material profiles linked to material concepts, with profile types GLOBAL_REFERENCE, ORGANISATION, FACILITY, BATCH, HISTORICAL'"
    )
    op.execute(
        "COMMENT ON COLUMN material_profiles.profile_type IS 'Profile type: GLOBAL_REFERENCE, ORGANISATION, FACILITY, BATCH, or HISTORICAL'"
    )
    op.execute(
        "COMMENT ON COLUMN material_profiles.profile_status IS 'Profile status: ACTIVE, ARCHIVED, or SUPERSEDED'"
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_mpo_sbv", "material_property_observations", type_="foreignkey"
    )
    op.drop_constraint(
        "fk_mpo_mcid", "material_property_observations", type_="foreignkey"
    )
    op.drop_index("ix_mpo_sbv", table_name="material_property_observations")
    op.drop_index("ix_mpo_mcid", table_name="material_property_observations")
    op.drop_column("material_property_observations", "measurement_condition_id")
    op.drop_column("material_property_observations", "superseded_by_version_id")
    op.drop_column("material_property_observations", "is_superseded")
    op.drop_column("material_property_observations", "boolean_value")
    op.drop_column("material_property_observations", "text_value")
    op.alter_column(
        "material_property_observations",
        "observation_status",
        new_column_name="review_status",
    )
    op.alter_column(
        "material_property_observations",
        "evidence_record_id",
        new_column_name="evidence_id",
    )

    op.drop_index("ov_created", table_name="observation_versions")
    op.drop_index("ov_ver", table_name="observation_versions")
    op.drop_index("ov_obs", table_name="observation_versions")
    op.drop_table("observation_versions")

    op.drop_index("ix_mc_pressure", table_name="measurement_conditions")
    op.drop_index("ix_mc_temp", table_name="measurement_conditions")
    op.drop_index("ix_mc_mpo", table_name="measurement_conditions")
    op.drop_table("measurement_conditions")

    # Comments removed: pg_description operations disabled for test environment
    # where permissions for pg_description table are restricted.
