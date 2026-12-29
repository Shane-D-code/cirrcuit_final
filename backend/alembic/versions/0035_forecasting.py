"""Supply and demand forecasting (Phase 9, Milestone 9C).

Adds:

- forecast_records: persisted supply/demand forecasts with status
  (CURRENT / STALE / INSUFFICIENT_DATA / DEGRADED / FAILED), horizon,
  geographic scope, confidence intervals, and backtest metrics.
- forecast_accuracy: stored backtest / rolling evaluation results per forecast.

All new tables are RLS-enabled with tenant isolation.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0035_forecasting"
down_revision: str | None = "0034_quality_intelligence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FORECAST_STATUS_VALUES = (
    "current",
    "stale",
    "insufficient_data",
    "degraded",
    "failed",
)

FORECAST_TYPE_VALUES = ("supply", "demand", "balance")


def upgrade() -> None:
    # ── forecast_records ───────────────────────────────────────────────
    op.create_table(
        "forecast_records",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("forecast_type", sa.String(length=16), nullable=False, index=True),
        sa.Column(
            "material_category", sa.String(length=128), nullable=True, index=True
        ),
        sa.Column("geographic_scope", sa.String(length=128), nullable=True, index=True),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column(
            "granularity",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'daily'"),
        ),
        sa.Column("model_type", sa.String(length=32), nullable=False),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("model_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "forecast_start", sa.DateTime(timezone=True), nullable=False, index=True
        ),
        sa.Column("forecast_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "forecast_values",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "forecast_dates",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "confidence_interval_lower",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "confidence_interval_upper",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("historical_std", sa.Float(), nullable=True),
        sa.Column(
            "error_metrics",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("train_samples", sa.Integer(), nullable=True),
        sa.Column("test_samples", sa.Integer(), nullable=True),
        sa.Column(
            "data_sufficient",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("warning", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'current'"),
            index=True,
        ),
        sa.Column(
            "generated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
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
            name="fk_forecast_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_forecast_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["model_id"],
            ["model_registry.id"],
            name="fk_forecast_model_model_registry",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_forecast_records"),
        sa.CheckConstraint(
            "forecast_type IN " + str(tuple(sorted(FORECAST_TYPE_VALUES))),
            name="ck_forecast_records_type_valid",
        ),
        sa.CheckConstraint(
            "status IN " + str(tuple(sorted(FORECAST_STATUS_VALUES))),
            name="ck_forecast_records_status_valid",
        ),
        sa.CheckConstraint(
            "horizon_days > 0", name="ck_forecast_records_horizon_positive"
        ),
    )
    op.create_index(
        "ix_forecast_records_organisation_id", "forecast_records", ["organisation_id"]
    )
    op.create_index(
        "ix_forecast_records_type_scope",
        "forecast_records",
        ["forecast_type", "material_category", "geographic_scope"],
    )
    op.create_index(
        "ix_forecast_records_status_generated",
        "forecast_records",
        ["status", "generated_at"],
    )

    # ── forecast_accuracy ──────────────────────────────────────────────
    op.create_table(
        "forecast_accuracy",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "forecast_record_id", sa.UUID(as_uuid=True), nullable=False, index=True
        ),
        sa.Column(
            "window_start", sa.DateTime(timezone=True), nullable=False, index=True
        ),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("mae", sa.Float(), nullable=True),
        sa.Column("rmse", sa.Float(), nullable=True),
        sa.Column("mape", sa.Float(), nullable=True),
        sa.Column("wmape", sa.Float(), nullable=True),
        sa.Column("bias", sa.Float(), nullable=True),
        sa.Column("interval_coverage", sa.Float(), nullable=True),
        sa.Column("test_samples", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_forecastacc_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["forecast_record_id"],
            ["forecast_records.id"],
            name="fk_forecastacc_forecast_forecast_records",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_forecast_accuracy"),
        sa.CheckConstraint(
            "mae IS NULL OR mae >= 0", name="ck_forecast_accuracy_mae_non_negative"
        ),
        sa.CheckConstraint(
            "rmse IS NULL OR rmse >= 0", name="ck_forecast_accuracy_rmse_non_negative"
        ),
    )
    op.create_index(
        "ix_forecast_accuracy_organisation_id", "forecast_accuracy", ["organisation_id"]
    )
    op.create_index(
        "ix_forecast_accuracy_forecast_window",
        "forecast_accuracy",
        ["forecast_record_id", "window_start"],
    )

    # ── Row-level security ─────────────────────────────────────────────
    for table in ("forecast_records", "forecast_accuracy"):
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
    for table in ("forecast_accuracy", "forecast_records"):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("forecast_accuracy")
    op.drop_table("forecast_records")
