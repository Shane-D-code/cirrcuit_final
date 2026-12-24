"""Industrial material ontology, extraction evidence, and job processing events.

Revision ID: 0005_material_ontology
Revises: 0004_orchestration
Create Date: 2026-12-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005_material_ontology"
down_revision: str | None = "0004_orchestration"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # material_families
    op.create_table(
        "material_families",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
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
        sa.PrimaryKeyConstraint("id", name="pk_material_families"),
        sa.UniqueConstraint("name", name="uq_material_families_name"),
    )
    op.create_index(
        "ix_material_families_name",
        "material_families",
        ["name"],
        unique=False,
    )

    # material_concepts
    op.create_table(
        "material_concepts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("canonical_code", sa.String(length=64), nullable=False),
        sa.Column("preferred_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "material_type",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "resource_classification",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "physical_form",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "canonical_unit_category",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "ontology_version",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column(
            "lifecycle_status",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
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
        sa.ForeignKeyConstraint(
            ["family_id"],
            ["material_families.id"],
            name="fk_material_concepts_family_id_material_families",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_concepts"),
        sa.UniqueConstraint("canonical_code", name="uq_material_concepts_canonical_code"),
    )
    op.create_index(
        "ix_material_concepts_canonical_code",
        "material_concepts",
        ["canonical_code"],
        unique=False,
    )
    op.create_index(
        "ix_material_concepts_family_id",
        "material_concepts",
        ["family_id"],
        unique=False,
    )

    # material_aliases
    op.create_table(
        "material_aliases",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("material_concept_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("alias_name", sa.String(length=255), nullable=False),
        sa.Column("normalised_alias", sa.String(length=255), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("alias_type", sa.String(length=100), nullable=False),
        sa.Column(
            "confidence_level",
            sa.String(length=50),
            nullable=True,
        ),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column(
            "evidence_reference",
            postgresql.UUID(as_uuid=True),
            nullable=True,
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
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_material_aliases_material_concept_id_material_concepts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_reference"],
            ["evidence_records.id"],
            name="fk_material_aliases_evidence_reference_evidence_records",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_aliases"),
        sa.UniqueConstraint(
            "material_concept_id", "alias_name",
            name="uq_material_aliases_concept_alias",
        ),
    )
    op.create_index(
        "ix_material_aliases_material_concept_id",
        "material_aliases",
        ["material_concept_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_aliases_alias_name",
        "material_aliases",
        ["alias_name"],
        unique=False,
    )
    op.create_index(
        "ix_material_aliases_normalised_alias",
        "material_aliases",
        ["normalised_alias"],
        unique=False,
    )

    # material_relationships
    op.create_table(
        "material_relationships",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("source_material_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_material_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relationship_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_page", sa.Integer(), nullable=True),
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
            ["source_material_id"],
            ["material_concepts.id"],
            name="fk_material_relationships_source_material_id_material_concepts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_material_id"],
            ["material_concepts.id"],
            name="fk_material_relationships_target_material_id_material_concepts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_document_id"],
            ["industrial_documents.id"],
            name="fk_material_relationships_source_document_id_industrial_documents",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_relationships"),
    )
    op.create_index(
        "ix_material_relationships_source_material_id",
        "material_relationships",
        ["source_material_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_relationships_target_material_id",
        "material_relationships",
        ["target_material_id"],
        unique=False,
    )

    # measurement_dimensions
    op.create_table(
        "measurement_dimensions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("dimension_name", sa.String(length=100), nullable=False),
        sa.Column("base_unit", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_measurement_dimensions"),
        sa.UniqueConstraint("dimension_name", name="uq_measurement_dimensions_name"),
    )
    op.create_index(
        "ix_measurement_dimensions_dimension_name",
        "measurement_dimensions",
        ["dimension_name"],
        unique=False,
    )

    # unit_definitions
    op.create_table(
        "unit_definitions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("unit_name", sa.String(length=64), nullable=False),
        sa.Column("unit_symbol", sa.String(length=32), nullable=False),
        sa.Column("dimension_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "conversion_to_base",
            sa.Float(),
            nullable=True,
        ),
        sa.Column("base_unit_symbol", sa.String(length=64), nullable=True),
        sa.Column(
            "is_dimensionless",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("offset_constant", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["dimension_id"],
            ["measurement_dimensions.id"],
            name="fk_unit_definitions_dimension_id_measurement_dimensions",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_unit_definitions"),
        sa.UniqueConstraint("unit_symbol", name="uq_unit_definitions_unit_symbol"),
    )
    op.create_index(
        "ix_unit_definitions_dimension_id",
        "unit_definitions",
        ["dimension_id"],
        unique=False,
    )

    # unit_conversion_rules
    op.create_table(
        "unit_conversion_rules",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("from_unit_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("to_unit_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("conversion_factor", sa.Float(), nullable=False),
        sa.Column("offset_constant", sa.Float(), nullable=True, server_default=sa.text("0")),
        sa.Column("conversion_type", sa.String(length=64), nullable=False),
        sa.Column(
            "is_reversible",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["from_unit_id"],
            ["unit_definitions.id"],
            name="fk_unit_conversion_rules_from_unit_id_unit_definitions",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["to_unit_id"],
            ["unit_definitions.id"],
            name="fk_unit_conversion_rules_to_unit_id_unit_definitions",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_unit_conversion_rules"),
    )
    op.create_index(
        "ix_unit_conversion_rules_from_unit_id",
        "unit_conversion_rules",
        ["from_unit_id"],
        unique=False,
    )
    op.create_index(
        "ix_unit_conversion_rules_to_unit_id",
        "unit_conversion_rules",
        ["to_unit_id"],
        unique=False,
    )

    # material_property_definitions
    op.create_table(
        "material_property_definitions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("property_code", sa.String(length=64), nullable=False),
        sa.Column("preferred_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("property_category", sa.String(length=100), nullable=False),
        sa.Column("data_type", sa.String(length=50), nullable=False),
        sa.Column("canonical_unit", sa.String(length=64), nullable=True),
        sa.Column("measurement_dimension", sa.String(length=64), nullable=False),
        sa.Column("measurement_method", sa.String(length=255), nullable=True),
        sa.Column(
            "is_quantitative",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "is_condition_dependent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "is_identity_defining",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "applicable_material_types",
            postgresql.ARRAY(sa.String()),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
        sa.Column(
            "valid_measurement_units",
            postgresql.ARRAY(sa.String()),
            nullable=True,
        ),
        sa.Column("min_value", sa.Float(), nullable=True),
        sa.Column("max_value", sa.Float(), nullable=True),
        sa.Column(
            "ontology_version",
            sa.String(length=64),
            nullable=False,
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
        sa.PrimaryKeyConstraint("id", name="pk_material_property_definitions"),
        sa.UniqueConstraint("property_code", name="uq_material_property_definitions_code"),
    )
    op.create_index(
        "ix_material_property_definitions_property_code",
        "material_property_definitions",
        ["property_code"],
        unique=False,
    )
    op.create_index(
        "ix_material_property_definitions_measurement_dimension",
        "material_property_definitions",
        ["measurement_dimension"],
        unique=False,
    )

    # material_profiles
    op.create_table(
        "material_profiles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "material_concept_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "profile_type",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column("profile_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("geographic_scope", sa.String(length=255), nullable=True),
        sa.Column("industrial_sector", sa.String(length=255), nullable=True),
        sa.Column("facility_reference", sa.String(length=255), nullable=True),
        sa.Column(
            "source_classification",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "profile_status",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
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
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_material_profiles_material_concept_id_material_concepts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_material_profiles_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_profiles"),
    )
    op.create_index(
        "ix_material_profiles_material_concept_id",
        "material_profiles",
        ["material_concept_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_profiles_organisation_id",
        "material_profiles",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_profiles_profile_type",
        "material_profiles",
        ["profile_type"],
        unique=False,
    )
    op.create_index(
        "ix_material_profiles_profile_status",
        "material_profiles",
        ["profile_status"],
        unique=False,
    )

    # material_property_observations
    op.create_table(
        "material_property_observations",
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
            "material_concept_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "property_definition_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("property_name", sa.String(length=255), nullable=False),
        sa.Column("canonical_property", sa.String(length=255), nullable=True),
        sa.Column("raw_value", sa.Text(), nullable=False),
        sa.Column("numeric_value", sa.Float(), nullable=True),
        sa.Column("raw_unit", sa.String(length=64), nullable=True),
        sa.Column("canonical_unit", sa.String(length=64), nullable=True),
        sa.Column("normalised_value", sa.Float(), nullable=True),
        sa.Column("measurement_basis", sa.String(length=255), nullable=True),
        sa.Column("measurement_method", sa.String(length=255), nullable=True),
        sa.Column("test_standard", sa.String(length=255), nullable=True),
        sa.Column("sample_identifier", sa.String(length=255), nullable=True),
        sa.Column("sample_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("measurement_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_type", sa.String(length=100), nullable=True),
        sa.Column(
            "extraction_status",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'UNVERIFIED'::extraction_status"),
        ),
        sa.Column(
            "evidence_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "extraction_version_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "facility_reference",
            sa.String(length=255),
            nullable=True,
        ),
        sa.Column(
            "review_status",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'UNVERIFIED'"),
        ),
        sa.Column("confidence_score", sa.Float(), nullable=True),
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
            ["material_profile_id"],
            ["material_profiles.id"],
            name="fk_material_property_observations_material_profile_id_material_profiles",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_material_property_observations_material_concept_id_material_concepts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["property_definition_id"],
            ["material_property_definitions.id"],
            name="fk_material_property_observations_property_definition_id_material_property_definitions",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["evidence_records.id"],
            name="fk_material_property_observations_evidence_id_evidence_records",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["extraction_version_id"],
            ["extraction_versions.id"],
            name="fk_material_property_observations_extraction_version_id_extraction_versions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_material_property_observations_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_property_observations"),
    )
    op.create_index(
        "ix_material_property_observations_material_profile_id",
        "material_property_observations",
        ["material_profile_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_property_observations_material_concept_id",
        "material_property_observations",
        ["material_concept_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_property_observations_property_definition_id",
        "material_property_observations",
        ["property_definition_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_property_observations_organisation_id",
        "material_property_observations",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_material_property_observations_extraction_status",
        "material_property_observations",
        ["extraction_status"],
        unique=False,
    )
    op.create_index(
        "ix_material_property_observations_created_at",
        "material_property_observations",
        ["created_at"],
        unique=False,
    )

    # observation_reviews
    op.create_table(
        "observation_reviews",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "observation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "reviewer_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "review_action",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column(
            "review_date",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "previous_value",
            sa.Text(),
            nullable=True,
        ),
        sa.Column(
            "new_value",
            sa.Text(),
            nullable=True,
        ),
        sa.Column(
            "previous_unit",
            sa.String(length=64),
            nullable=True,
        ),
        sa.Column(
            "new_unit",
            sa.String(length=64),
            nullable=True,
        ),
        sa.Column(
            "previous_error_code",
            sa.String(length=80),
            nullable=True,
        ),
        sa.Column(
            "new_error_code",
            sa.String(length=80),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["material_property_observations.id"],
            name="fk_observation_reviews_observation_id_material_property_observations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_observation_reviews_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"],
            ["users.id"],
            name="fk_observation_reviews_reviewer_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_observation_reviews"),
    )
    op.create_index(
        "ix_observation_reviews_observation_id",
        "observation_reviews",
        ["observation_id"],
        unique=False,
    )
    op.create_index(
        "ix_observation_reviews_organisation_id",
        "observation_reviews",
        ["organisation_id"],
        unique=False,
    )
    op.create_index(
        "ix_observation_reviews_reviewer_id",
        "observation_reviews",
        ["reviewer_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("observation_reviews")
    op.drop_table("material_property_observations")
    op.drop_table("material_profiles")
    op.drop_table("material_property_definitions")
    op.drop_table("unit_conversion_rules")
    op.drop_table("unit_definitions")
    op.drop_table("measurement_dimensions")
    op.drop_table("material_relationships")
    op.drop_table("material_aliases")
    op.drop_table("material_concepts")
    op.drop_table("material_families")