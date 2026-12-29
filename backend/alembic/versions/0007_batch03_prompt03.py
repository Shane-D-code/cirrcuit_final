"""Batch 03 Prompt 03: Universal material-application compatibility & suitability engine.

Revision ID: 0007_batch03_prompt03
Revises: 0006_batch03_prompt02
Create Date: 2026-12-25 00:02:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0007_batch03_prompt03"
down_revision: str | None = "0006_batch03_prompt02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # industrial_applications — possible industrial uses of a material.
    op.create_table(
        "industrial_applications",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("application_code", sa.String(length=64), nullable=False),
        sa.Column("preferred_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("industrial_sector", sa.String(length=100), nullable=True),
        sa.Column(
            "scope",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'ORGANISATION'"),
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "ontology_version",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'1.0'"),
        ),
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
            "scope IN ('GLOBAL', 'ORGANISATION')",
            name="ck_industrial_applications_scope",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_industrial_applications_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_industrial_applications"),
        sa.UniqueConstraint(
            "application_code", name="uq_industrial_applications_application_code"
        ),
    )
    op.create_index(
        "ix_industrial_applications_application_code",
        "industrial_applications",
        ["application_code"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_applications_organisation_id",
        "industrial_applications",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_applications_scope",
        "industrial_applications",
        ["scope"],
        unique=False,
    )
    op.create_index(
        "ix_industrial_applications_is_active",
        "industrial_applications",
        ["is_active"],
        unique=False,
    )

    # application_requirements — technical requirements relevant to an application.
    op.create_table(
        "application_requirements",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "application_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("requirement_code", sa.String(length=64), nullable=False),
        sa.Column("preferred_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "requirement_type",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column(
            "property_definition_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("required_value", sa.Text(), nullable=True),
        sa.Column("required_unit", sa.String(length=64), nullable=True),
        sa.Column("min_value", sa.Float(), nullable=True),
        sa.Column("max_value", sa.Float(), nullable=True),
        sa.Column(
            "is_mandatory", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("test_method", sa.String(length=255), nullable=True),
        sa.Column("test_standard", sa.String(length=255), nullable=True),
        sa.Column("measurement_basis", sa.String(length=50), nullable=True),
        sa.Column("conditions_description", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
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
            "requirement_type IN ('CHEMICAL_COMPOSITION', 'PARTICLE_SIZE', 'MOISTURE', "
            "'DENSITY', 'STRENGTH', 'LEACHABILITY', 'CONTAMINANT_CONCENTRATION', "
            "'PHYSICAL_STABILITY', 'FUNCTIONAL_PERFORMANCE', 'OTHER')",
            name="ck_application_requirements_type",
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["industrial_applications.id"],
            name="fk_app_req_app_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["property_definition_id"],
            ["material_property_definitions.id"],
            name="fk_app_req_prop_def_id",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_application_requirements"),
        sa.UniqueConstraint(
            "application_id", "requirement_code", name="uq_app_req_app_code"
        ),
    )
    op.create_index(
        "ix_application_requirements_application_id",
        "application_requirements",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        "ix_application_requirements_requirement_code",
        "application_requirements",
        ["requirement_code"],
        unique=False,
    )
    op.create_index(
        "ix_application_requirements_requirement_type",
        "application_requirements",
        ["requirement_type"],
        unique=False,
    )
    op.create_index(
        "ix_application_requirements_property_definition_id",
        "application_requirements",
        ["property_definition_id"],
        unique=False,
    )
    op.create_index(
        "ix_application_requirements_is_mandatory",
        "application_requirements",
        ["is_mandatory"],
        unique=False,
    )

    # material_application_suitability — overall assessment linking a material profile to an application.
    op.create_table(
        "material_application_suitability",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "material_profile_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "application_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "assessment_status",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'DRAFT'"),
        ),
        sa.Column("overall_outcome", sa.Text(), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("recommendation", sa.Text(), nullable=True),
        sa.Column("further_testing_required", sa.Text(), nullable=True),
        sa.Column(
            "assessed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("assessed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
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
            "assessment_status IN ('DRAFT', 'COMPLETED', 'REQUIRES_REVIEW')",
            name="ck_material_application_suitability_status",
        ),
        sa.ForeignKeyConstraint(
            ["material_profile_id"],
            ["material_profiles.id"],
            name="fk_mas_profile_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["industrial_applications.id"],
            name="fk_mas_application_id",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_material_application_suitability_org_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["assessed_by_user_id"],
            ["users.id"],
            name="fk_material_application_suitability_assessed_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_application_suitability"),
        sa.UniqueConstraint(
            "material_profile_id",
            "application_id",
            name="uq_material_application_suitability_profile_app",
        ),
    )
    op.create_index(
        "ix_material_application_suitability_profile_id",
        "material_application_suitability",
        ["material_profile_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_application_suitability_application_id",
        "material_application_suitability",
        ["application_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_application_suitability_org_id",
        "material_application_suitability",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_application_suitability_assessed_at",
        "material_application_suitability",
        ["assessed_at"],
        unique=False,
    )

    # application_requirement_assessments — per-requirement assessment outcomes.
    op.create_table(
        "application_requirement_assessments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "suitability_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "requirement_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "outcome",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column("comparability_grade", sa.String(length=64), nullable=True),
        sa.Column("observation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("evidence_record_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("measured_value", sa.Text(), nullable=True),
        sa.Column("measured_unit", sa.String(length=64), nullable=True),
        sa.Column("conversion_factor", sa.Float(), nullable=True),
        sa.Column("conditions_match", sa.Boolean(), nullable=True),
        sa.Column("conditions_description", sa.Text(), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("uncertainty_notes", sa.Text(), nullable=True),
        sa.Column("further_testing_required", sa.Text(), nullable=True),
        sa.Column(
            "review_status",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'UNREVIEWED'"),
        ),
        sa.Column("reviewed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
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
            "outcome IN ('SATISFIED', 'PARTIALLY_SATISFIED', 'NOT_SATISFIED', "
            "'EVIDENCE_MISSING', 'REQUIRES_TECHNICAL_REVIEW')",
            name="ck_application_requirement_assessments_outcome",
        ),
        sa.CheckConstraint(
            "comparability_grade IN ('DIRECT', 'AFTER_CONVERSION', 'CONDITIONAL', "
            "'INCOMPARABLE', 'UNKNOWN')",
            name="ck_application_requirement_assessments_grade",
        ),
        sa.ForeignKeyConstraint(
            ["suitability_id"],
            ["material_application_suitability.id"],
            name="fk_ara_suitability_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requirement_id"],
            ["application_requirements.id"],
            name="fk_ara_requirement_id",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["material_property_observations.id"],
            name="fk_ara_observation_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_record_id"],
            ["evidence_records.id"],
            name="fk_ara_evidence_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_user_id"],
            ["users.id"],
            name="fk_ara_reviewed_by_user_id",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_application_requirement_assessments"),
    )
    op.create_index(
        "ix_app_req_assessments_suitability_id",
        "application_requirement_assessments",
        ["suitability_id"],
        unique=False,
    )
    op.create_index(
        "ix_app_req_assessments_requirement_id",
        "application_requirement_assessments",
        ["requirement_id"],
        unique=False,
    )
    op.create_index(
        "ix_app_req_assessments_outcome",
        "application_requirement_assessments",
        ["outcome"],
        unique=False,
    )
    op.create_index(
        "ix_app_req_assessments_observation_id",
        "application_requirement_assessments",
        ["observation_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_app_req_assessments_observation_id",
        table_name="application_requirement_assessments",
    )
    op.drop_index(
        "ix_app_req_assessments_outcome",
        table_name="application_requirement_assessments",
    )
    op.drop_index(
        "ix_app_req_assessments_requirement_id",
        table_name="application_requirement_assessments",
    )
    op.drop_index(
        "ix_app_req_assessments_suitability_id",
        table_name="application_requirement_assessments",
    )
    op.drop_table("application_requirement_assessments")
    op.drop_index(
        "ix_material_application_suitability_assessed_at",
        table_name="material_application_suitability",
    )
    op.drop_index(
        "ix_material_application_suitability_org_id",
        table_name="material_application_suitability",
    )
    op.drop_index(
        "ix_material_application_suitability_application_id",
        table_name="material_application_suitability",
    )
    op.drop_index(
        "ix_material_application_suitability_profile_id",
        table_name="material_application_suitability",
    )
    op.drop_table("material_application_suitability")
    op.drop_index(
        "ix_application_requirements_is_mandatory",
        table_name="application_requirements",
    )
    op.drop_index(
        "ix_application_requirements_property_definition_id",
        table_name="application_requirements",
    )
    op.drop_index(
        "ix_application_requirements_requirement_type",
        table_name="application_requirements",
    )
    op.drop_index(
        "ix_application_requirements_requirement_code",
        table_name="application_requirements",
    )
    op.drop_index(
        "ix_application_requirements_application_id",
        table_name="application_requirements",
    )
    op.drop_table("application_requirements")
    op.drop_index(
        "ix_industrial_applications_is_active", table_name="industrial_applications"
    )
    op.drop_index(
        "ix_industrial_applications_scope", table_name="industrial_applications"
    )
    op.drop_index(
        "ix_industrial_applications_organisation_id",
        table_name="industrial_applications",
    )
    op.drop_index(
        "ix_industrial_applications_application_code",
        table_name="industrial_applications",
    )
    op.drop_table("industrial_applications")
