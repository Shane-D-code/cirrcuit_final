"""Resource recovery intelligence (Phase 9, Milestone 9D).

Adds:

- resource_recovery_opportunities: identified material-to-application
  recovery opportunities with technical/regulatory assessment and evidence.
- recommendation_reviews: human review workflow for resource recovery
  recommendations.
- processing_requirements: structured pre-processing / treatment guidance
  for material-to-application pathways.

All new tables are RLS-enabled with tenant isolation.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0036_resource_recovery"
down_revision: str | None = "0035_forecasting"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OPPORTUNITY_STATUS_VALUES = (
    "identified",
    "under_review",
    "approved",
    "rejected",
    "in_progress",
    "completed",
    "archived",
)

RECOMMENDATION_OUTCOME_VALUES = (
    "potentially_suitable",
    "conditionally_suitable",
    "insufficient_information",
    "technically_unsuitable",
    "regulatory_review_required",
)

PROCESSING_CATEGORY_VALUES = (
    "drying",
    "separation",
    "screening",
    "blending",
    "treatment",
    "quality_stabilization",
    "other",
)


def upgrade() -> None:
    # ── resource_recovery_opportunities ────────────────────────────────
    op.create_table(
        "resource_recovery_opportunities",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "source_facility_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "material_profile_id", sa.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column(
            "material_concept_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "target_application_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("target_application_name", sa.String(length=255), nullable=True),
        sa.Column("target_industry", sa.String(length=100), nullable=True),
        sa.Column(
            "opportunity_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'identified'"),
            index=True,
        ),
        sa.Column("technical_assessment", sa.Text(), nullable=True),
        sa.Column("evidence_status", sa.String(length=64), nullable=True),
        sa.Column("regulatory_assessment", sa.Text(), nullable=True),
        sa.Column(
            "processing_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("estimated_quantity", sa.Float(), nullable=True),
        sa.Column("quantity_unit", sa.String(length=32), nullable=True),
        sa.Column("geographic_scope", sa.String(length=128), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("reviewer_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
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
            name="fk_opportunity_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_facility_id"],
            ["facilities.id"],
            name="fk_opportunity_facility_facilities",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_profile_id"],
            ["material_profiles.id"],
            name="fk_opportunity_profile_material_profiles",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_opportunity_concept_material_concepts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["target_application_id"],
            ["industrial_applications.id"],
            name="fk_opportunity_application_industrial_applications",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_opportunity_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_resource_recovery_opportunities"),
        sa.CheckConstraint(
            "opportunity_status IN " + str(tuple(sorted(OPPORTUNITY_STATUS_VALUES))),
            name="ck_resource_recovery_opportunities_status_valid",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_resource_recovery_opportunities_confidence_range",
        ),
        sa.CheckConstraint(
            "estimated_quantity IS NULL OR estimated_quantity >= 0",
            name="ck_resource_recovery_opportunities_quantity_non_negative",
        ),
    )
    op.create_index(
        "ix_resource_recovery_opportunities_organisation_id",
        "resource_recovery_opportunities",
        ["organisation_id"],
    )
    op.create_index(
        "ix_resource_recovery_opportunities_profile_status",
        "resource_recovery_opportunities",
        ["material_profile_id", "opportunity_status"],
    )

    # ── recommendation_reviews ─────────────────────────────────────────
    op.create_table(
        "recommendation_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("opportunity_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("review_status", sa.String(length=32), nullable=False, index=True),
        sa.Column("outcome", sa.String(length=64), nullable=True),
        sa.Column("reviewer_user_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column(
            "evidence_references",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "reviewed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_recreview_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["opportunity_id"],
            ["resource_recovery_opportunities.id"],
            name="fk_recreview_opportunity_resource_recovery_opportunities",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_recreview_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_recommendation_reviews"),
        sa.CheckConstraint(
            "review_status IN " + str(tuple(sorted(OPPORTUNITY_STATUS_VALUES))),
            "ck_recommendation_reviews_review_status_valid",
        ),
        sa.CheckConstraint(
            "outcome IS NULL OR outcome IN "
            + str(tuple(sorted(RECOMMENDATION_OUTCOME_VALUES))),
            "ck_recommendation_reviews_outcome_valid",
        ),
    )
    op.create_index(
        "ix_recommendation_reviews_organisation_id",
        "recommendation_reviews",
        ["organisation_id"],
    )
    op.create_index(
        "ix_recommendation_reviews_opportunity_status",
        "recommendation_reviews",
        ["opportunity_id", "review_status"],
    )

    # ── processing_requirements ────────────────────────────────────────
    op.create_table(
        "processing_requirements",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "material_category", sa.String(length=128), nullable=True, index=True
        ),
        sa.Column("target_application", sa.String(length=255), nullable=True),
        sa.Column(
            "processing_category", sa.String(length=64), nullable=False, index=True
        ),
        sa.Column("technical_rationale", sa.Text(), nullable=True),
        sa.Column(
            "applicable_property_conditions",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
            index=True,
        ),
        sa.Column("limitations", sa.Text(), nullable=True),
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
            name="fk_processing_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_processing_requirements"),
        sa.CheckConstraint(
            "processing_category IN " + str(tuple(sorted(PROCESSING_CATEGORY_VALUES))),
            "ck_processing_requirements_category_valid",
        ),
        sa.CheckConstraint(
            "review_status IN ('pending','approved','rejected','needs_revision')",
            "ck_processing_requirements_review_status_valid",
        ),
    )
    op.create_index(
        "ix_processing_requirements_organisation_id",
        "processing_requirements",
        ["organisation_id"],
    )

    # ── Row-level security ─────────────────────────────────────────────
    for table in (
        "resource_recovery_opportunities",
        "recommendation_reviews",
        "processing_requirements",
    ):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY {table}_tenant_isolation
            ON {table}
            USING (
                organisation_id IS NULL
                OR organisation_id = current_setting('circuit.tenant_org_id', true)::uuid
            )
            """
        )


def downgrade() -> None:
    for table in (
        "processing_requirements",
        "recommendation_reviews",
        "resource_recovery_opportunities",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("processing_requirements")
    op.drop_table("recommendation_reviews")
    op.drop_table("resource_recovery_opportunities")
