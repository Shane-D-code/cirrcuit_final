"""Material quality intelligence (Phase 9, Milestone 9B).

Adds:

- material_quality_anomalies: detected material observation anomalies with
  severity, detection method, expected range, explanation and review status.
- anomaly_reviews: human review workflow for anomalies
  (DETECTED → UNDER_REVIEW → CONFIRMED / DISMISSED / NEEDS_LAB_TEST).
- quality_reviews: human review workflow for material property predictions.

All new tables are RLS-enabled with tenant isolation.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0034_quality_intelligence"
down_revision: str | None = "0033_ml_intelligence_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ANOMALY_SEVERITY_VALUES = ("info", "low", "medium", "high", "critical")
ANOMALY_REVIEW_STATUS_VALUES = (
    "detected",
    "under_review",
    "confirmed",
    "dismissed",
    "needs_lab_test",
)
QUALITY_REVIEW_STATUS_VALUES = (
    "pending",
    "approved",
    "rejected",
    "needs_revision",
)


def upgrade() -> None:
    # ── material_quality_anomalies ──────────────────────────────────────
    op.create_table(
        "material_quality_anomalies",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "material_profile_id", sa.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column(
            "material_concept_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("observation_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("property_name", sa.String(length=255), nullable=False, index=True),
        sa.Column("observed_value", sa.Float(), nullable=True),
        sa.Column("unit", sa.String(length=64), nullable=True),
        sa.Column("expected_min", sa.Float(), nullable=True),
        sa.Column("expected_max", sa.Float(), nullable=True),
        sa.Column("detection_method", sa.String(length=64), nullable=False, index=True),
        sa.Column("anomaly_score", sa.Float(), nullable=True),
        sa.Column("severity", sa.String(length=32), nullable=False, index=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column(
            "supporting_observation_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'detected'"),
            index=True,
        ),
        sa.Column("reviewer_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column(
            "detection_timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.Column("model_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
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
            ["organisation_id"],
            ["organisations.id"],
            name="fk_anomaly_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["material_profile_id"],
            ["material_profiles.id"],
            name="fk_anomaly_profile_material_profiles",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_anomaly_concept_material_concepts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["observation_id"],
            ["material_property_observations.id"],
            name="fk_anomaly_observation_material_property_observations",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_anomaly_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["model_registry.id"],
            name="fk_anomaly_model_model_registry",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_anomaly_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_material_quality_anomalies"),
        sa.CheckConstraint(
            "severity IN " + str(tuple(sorted(ANOMALY_SEVERITY_VALUES))),
            name="ck_material_quality_anomalies_severity_valid",
        ),
        sa.CheckConstraint(
            "review_status IN " + str(tuple(sorted(ANOMALY_REVIEW_STATUS_VALUES))),
            name="ck_material_quality_anomalies_review_status_valid",
        ),
        sa.CheckConstraint(
            "anomaly_score IS NULL OR anomaly_score >= 0",
            name="ck_material_quality_anomalies_score_non_negative",
        ),
    )
    op.create_index(
        "ix_material_quality_anomalies_organisation_id",
        "material_quality_anomalies",
        ["organisation_id"],
    )
    op.create_index(
        "ix_material_quality_anomalies_profile_status",
        "material_quality_anomalies",
        ["material_profile_id", "review_status"],
    )
    op.create_index(
        "ix_material_quality_anomalies_detection",
        "material_quality_anomalies",
        ["detection_timestamp", "severity"],
    )

    # ── anomaly_reviews ─────────────────────────────────────────────────
    op.create_table(
        "anomaly_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("anomaly_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("review_status", sa.String(length=32), nullable=False, index=True),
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
            name="fk_anomalyreview_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["anomaly_id"],
            ["material_quality_anomalies.id"],
            name="fk_anomalyreview_anomaly_material_quality_anomalies",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_anomalyreview_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_anomaly_reviews"),
        sa.CheckConstraint(
            "review_status IN " + str(tuple(sorted(ANOMALY_REVIEW_STATUS_VALUES))),
            name="ck_anomaly_reviews_review_status_valid",
        ),
    )
    op.create_index(
        "ix_anomaly_reviews_organisation_id", "anomaly_reviews", ["organisation_id"]
    )
    op.create_index(
        "ix_anomaly_reviews_anomaly_status",
        "anomaly_reviews",
        ["anomaly_id", "review_status"],
    )

    # ── quality_reviews ─────────────────────────────────────────────────
    op.create_table(
        "quality_reviews",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "prediction_record_id", sa.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column("review_status", sa.String(length=32), nullable=False, index=True),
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
            name="fk_qualityreview_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["prediction_record_id"],
            ["prediction_records.id"],
            name="fk_qualityreview_prediction_prediction_records",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_user_id"],
            ["users.id"],
            name="fk_qualityreview_reviewer_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_quality_reviews"),
        sa.CheckConstraint(
            "review_status IN " + str(tuple(sorted(QUALITY_REVIEW_STATUS_VALUES))),
            name="ck_quality_reviews_review_status_valid",
        ),
    )
    op.create_index(
        "ix_quality_reviews_organisation_id", "quality_reviews", ["organisation_id"]
    )
    op.create_index(
        "ix_quality_reviews_prediction_status",
        "quality_reviews",
        ["prediction_record_id", "review_status"],
    )

    # ── Row-level security ──────────────────────────────────────────────
    for table in (
        "material_quality_anomalies",
        "anomaly_reviews",
        "quality_reviews",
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
        "quality_reviews",
        "anomaly_reviews",
        "material_quality_anomalies",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("quality_reviews")
    op.drop_table("anomaly_reviews")
    op.drop_table("material_quality_anomalies")
