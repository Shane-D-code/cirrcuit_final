"""ML intelligence foundation (Phase 9, Milestone 9A).

Adds:

- prediction_records: provenance for every ML prediction (type, inputs,
  model/dataset/feature versions, output, confidence, explanation, timestamp,
  status, human feedback).
- data_drift_records: drift monitoring results per model/dataset/feature.
- Extends model_registry.model_type check constraint with Phase 9 types:
  anomaly_detector, regressor, forecaster, ranker.

No existing tables are modified except the check constraint extension.
All new tables are RLS-enabled with tenant isolation.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0033_ml_intelligence_foundation"
down_revision: str | None = "0032_exchange_policy"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MODEL_TYPE_VALUES = (
    "anomaly_detector",
    "classifier",
    "embedding",
    "forecaster",
    "ner",
    "ranker",
    "regressor",
    "reranker",
    "extraction",
    "other",
)

PREDICTION_STATUS_VALUES = ("pending", "completed", "failed", "superseded")

DRIFT_SEVERITY_VALUES = ("low", "medium", "high", "critical")


def upgrade() -> None:
    # ── Extend model_registry model_type check constraint ────────────────
    op.drop_constraint(
        "ck_model_registry_model_type_valid", "model_registry", type_="check"
    )
    op.create_check_constraint(
        "ck_model_registry_model_type_valid",
        "model_registry",
        "model_type IN " + str(tuple(sorted(MODEL_TYPE_VALUES))),
    )

    # ── prediction_records ───────────────────────────────────────────────
    op.create_table(
        "prediction_records",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("prediction_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("model_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("feature_version", sa.String(length=64), nullable=True),
        sa.Column(
            "input_references",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "prediction_output",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("uncertainty", sa.Float(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column(
            "prediction_timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
            index=True,
        ),
        sa.Column("human_feedback", postgresql.JSONB(), nullable=True),
        sa.Column("human_feedback_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("human_feedback_user_id", sa.UUID(as_uuid=True), nullable=True),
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
            name="fk_predrec_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["model_registry.id"],
            name="fk_predrec_model_model_registry",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_predrec_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["human_feedback_user_id"],
            ["users.id"],
            name="fk_predrec_feedback_user_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_prediction_records"),
        sa.CheckConstraint(
            "status IN " + str(tuple(sorted(PREDICTION_STATUS_VALUES))),
            name="ck_prediction_records_status_valid",
        ),
        sa.CheckConstraint(
            "length(trim(prediction_type)) > 0",
            name="ck_prediction_records_type_not_blank",
        ),
    )
    op.create_index(
        "ix_prediction_records_organisation_id",
        "prediction_records",
        ["organisation_id"],
    )
    op.create_index(
        "ix_prediction_records_type_status",
        "prediction_records",
        ["prediction_type", "status"],
    )
    op.create_index(
        "ix_prediction_records_model_version",
        "prediction_records",
        ["model_id", "model_version"],
    )

    # ── data_drift_records ───────────────────────────────────────────────
    op.create_table(
        "data_drift_records",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("model_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("feature_name", sa.String(length=128), nullable=False, index=True),
        sa.Column("drift_metric", sa.String(length=64), nullable=False),
        sa.Column("drift_score", sa.Float(), nullable=False),
        sa.Column("drift_threshold", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False, index=True),
        sa.Column(
            "drift_details",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "detected_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.Column(
            "resolved", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_driftrec_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["model_registry.id"],
            name="fk_driftrec_model_model_registry",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_driftrec_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_data_drift_records"),
        sa.CheckConstraint(
            "severity IN " + str(tuple(sorted(DRIFT_SEVERITY_VALUES))),
            name="ck_data_drift_records_severity_valid",
        ),
        sa.CheckConstraint(
            "drift_score >= 0",
            name="ck_data_drift_records_score_non_negative",
        ),
        sa.CheckConstraint(
            "drift_threshold >= 0",
            name="ck_data_drift_records_threshold_non_negative",
        ),
    )
    op.create_index(
        "ix_data_drift_records_organisation_id",
        "data_drift_records",
        ["organisation_id"],
    )
    op.create_index(
        "ix_data_drift_records_feature",
        "data_drift_records",
        ["feature_name", "detected_at"],
    )
    op.create_index(
        "ix_data_drift_records_model_severity",
        "data_drift_records",
        ["model_id", "severity"],
    )

    # ── Row-level security ───────────────────────────────────────────────
    for table in ("prediction_records", "data_drift_records"):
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
    for table in ("data_drift_records", "prediction_records"):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("data_drift_records")
    op.drop_table("prediction_records")

    # Restore original model_type check constraint
    op.drop_constraint(
        "ck_model_registry_model_type_valid", "model_registry", type_="check"
    )
    op.create_check_constraint(
        "ck_model_registry_model_type_valid",
        "model_registry",
        "model_type IN ('embedding','classifier','ner','reranker','extraction','other')",
    )
