"""Predictive exchange intelligence (Phase 9, Milestone 9E).

Adds:

- exchange_opportunities: consolidated supply-demand opportunities with
  predictive scoring and explanations.
- conversion_predictions: listing conversion likelihood predictions.
- fulfilment_risk_assessments: fulfilment risk predictions (late delivery,
  delivery failure, quantity discrepancy).
- cost_estimates: delivered cost predictions.
- predictive_alerts: alert records for high-potential opportunities and risks.

All new tables are RLS-enabled with tenant isolation.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0038_predictive_exchange"
down_revision: str | None = "0037_rec_reviews_upd"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OPPORTUNITY_TYPE_VALUES = (
    "potential_buyer",
    "potential_supplier",
    "regional_surplus",
    "regional_shortage",
    "material_recovery",
    "logistics_bottleneck",
)

RISK_LEVEL_VALUES = ("low", "medium", "high", "critical")

CONVERSION_STAGE_VALUES = (
    "listing_viewed",
    "match_generated",
    "offer_submitted",
    "quote_accepted",
    "order_created",
    "shipment_completed",
)

ALERT_SEVERITY_VALUES = ("info", "low", "medium", "high", "critical")

ALERT_STATUS_VALUES = ("pending", "sent", "acknowledged", "dismissed", "expired")


def upgrade() -> None:
    # ── exchange_opportunities ─────────────────────────────────────────
    op.create_table(
        "exchange_opportunities",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("opportunity_type", sa.String(length=64), nullable=False, index=True),
        sa.Column(
            "material_concept_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "supply_listing_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "demand_listing_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("source_organisation_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("target_organisation_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("match_result_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("deterministic_score", sa.Float(), nullable=True),
        sa.Column("predictive_score", sa.Float(), nullable=True),
        sa.Column("combined_score", sa.Float(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("geographic_scope", sa.String(length=128), nullable=True),
        sa.Column("estimated_quantity", sa.Float(), nullable=True),
        sa.Column("quantity_unit", sa.String(length=32), nullable=True),
        sa.Column("estimated_delivered_cost", sa.Float(), nullable=True),
        sa.Column("cost_currency", sa.String(length=3), nullable=True),
        sa.Column(
            "opportunity_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'identified'"),
            index=True,
        ),
        sa.Column("regulatory_readiness", sa.String(length=64), nullable=True),
        sa.Column("fulfilment_feasibility", sa.String(length=64), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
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
            name="fk_opp_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_opp_concept_material_concepts",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["supply_listing_id"],
            ["supply_listings.id"],
            name="fk_opp_supply_supply_listings",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["demand_listing_id"],
            ["demand_listings.id"],
            name="fk_opp_demand_demand_listings",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["match_result_id"],
            ["match_results.id"],
            name="fk_opp_match_match_results",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_opp_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_exchange_opportunities"),
        sa.CheckConstraint(
            "opportunity_type IN " + str(tuple(sorted(OPPORTUNITY_TYPE_VALUES))),
            name="ck_exchange_opportunities_type_valid",
        ),
        sa.CheckConstraint(
            "predictive_score IS NULL OR (predictive_score >= 0 AND predictive_score <= 1)",
            name="ck_exchange_opportunities_predictive_score_range",
        ),
        sa.CheckConstraint(
            "deterministic_score IS NULL OR (deterministic_score >= 0 AND deterministic_score <= 1)",
            name="ck_exchange_opportunities_deterministic_score_range",
        ),
        sa.CheckConstraint(
            "combined_score IS NULL OR (combined_score >= 0 AND combined_score <= 1)",
            name="ck_exchange_opportunities_combined_score_range",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_exchange_opportunities_confidence_range",
        ),
    )
    op.create_index(
        "ix_exchange_opportunities_organisation_id",
        "exchange_opportunities",
        ["organisation_id"],
    )
    op.create_index(
        "ix_exchange_opportunities_type_status",
        "exchange_opportunities",
        ["opportunity_type", "opportunity_status"],
    )

    # ── conversion_predictions ─────────────────────────────────────────
    op.create_table(
        "conversion_predictions",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("listing_id", sa.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("listing_type", sa.String(length=16), nullable=False),
        sa.Column("target_stage", sa.String(length=64), nullable=False, index=True),
        sa.Column("conversion_probability", sa.Float(), nullable=False),
        sa.Column("confidence_interval_lower", sa.Float(), nullable=True),
        sa.Column("confidence_interval_upper", sa.Float(), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "feature_contributions",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column(
            "prediction_timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.Column(
            "data_sufficient",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("warning", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_conversion_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_conversion_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_conversion_predictions"),
        sa.CheckConstraint(
            "listing_type IN ('supply','demand')",
            name="ck_conversion_predictions_listing_type_valid",
        ),
        sa.CheckConstraint(
            "conversion_probability >= 0 AND conversion_probability <= 1",
            name="ck_conversion_predictions_probability_range",
        ),
    )
    op.create_index(
        "ix_conversion_predictions_organisation_id",
        "conversion_predictions",
        ["organisation_id"],
    )
    op.create_index(
        "ix_conversion_predictions_listing_stage",
        "conversion_predictions",
        ["listing_id", "target_stage"],
    )

    # ── fulfilment_risk_assessments ────────────────────────────────────
    op.create_table(
        "fulfilment_risk_assessments",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("order_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("shipment_id", sa.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("risk_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("risk_level", sa.String(length=32), nullable=False, index=True),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column(
            "risk_factors",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column(
            "recommended_actions",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "dataset_version_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "assessment_timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.Column(
            "data_sufficient",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("warning", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_risk_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name="fk_risk_order_orders",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_risk_shipment_shipments",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["dataset_version_id"],
            ["dataset_versions.id"],
            name="fk_risk_dataset_dataset_versions",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_fulfilment_risk_assessments"),
        sa.CheckConstraint(
            "risk_level IN " + str(tuple(sorted(RISK_LEVEL_VALUES))),
            "ck_fulfilment_risk_assessments_level_valid",
        ),
        sa.CheckConstraint(
            "risk_score >= 0 AND risk_score <= 1",
            name="ck_fulfilment_risk_assessments_score_range",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_fulfilment_risk_assessments_confidence_range",
        ),
    )
    op.create_index(
        "ix_fulfilment_risk_assessments_organisation_id",
        "fulfilment_risk_assessments",
        ["organisation_id"],
    )
    op.create_index(
        "ix_fulfilment_risk_assessments_type_level",
        "fulfilment_risk_assessments",
        ["risk_type", "risk_level"],
    )

    # ── cost_estimates ─────────────────────────────────────────────────
    op.create_table(
        "cost_estimates",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "supply_listing_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "demand_listing_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column("origin_location", sa.String(length=255), nullable=True),
        sa.Column("destination_location", sa.String(length=255), nullable=True),
        sa.Column("distance_km", sa.Float(), nullable=True),
        sa.Column("quantity_tonnes", sa.Float(), nullable=True),
        sa.Column("estimated_freight_cost", sa.Float(), nullable=True),
        sa.Column("estimated_handling_cost", sa.Float(), nullable=True),
        sa.Column("estimated_total_cost", sa.Float(), nullable=True),
        sa.Column("cost_currency", sa.String(length=3), nullable=True),
        sa.Column(
            "cost_breakdown",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column(
            "data_sufficient",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("warning", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_cost_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["supply_listing_id"],
            ["supply_listings.id"],
            name="fk_cost_supply_supply_listings",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["demand_listing_id"],
            ["demand_listings.id"],
            name="fk_cost_demand_demand_listings",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_cost_estimates"),
        sa.CheckConstraint(
            "distance_km IS NULL OR distance_km >= 0",
            name="ck_cost_estimates_distance_non_negative",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_cost_estimates_confidence_range",
        ),
    )
    op.create_index(
        "ix_cost_estimates_organisation_id", "cost_estimates", ["organisation_id"]
    )

    # ── predictive_alerts ──────────────────────────────────────────────
    op.create_table(
        "predictive_alerts",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "organisation_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("alert_type", sa.String(length=64), nullable=False, index=True),
        sa.Column("severity", sa.String(length=32), nullable=False, index=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("related_entity_type", sa.String(length=64), nullable=True),
        sa.Column(
            "related_entity_id", sa.UUID(as_uuid=True), nullable=True, index=True
        ),
        sa.Column(
            "alert_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'pending'"),
            index=True,
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_by_user_id", sa.UUID(as_uuid=True), nullable=True),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column(
            "data_sufficient",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            index=True,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_alert_org_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["acknowledged_by_user_id"],
            ["users.id"],
            name="fk_alert_ack_user_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_predictive_alerts"),
        sa.CheckConstraint(
            "severity IN " + str(tuple(sorted(ALERT_SEVERITY_VALUES))),
            "ck_predictive_alerts_severity_valid",
        ),
        sa.CheckConstraint(
            "alert_status IN " + str(tuple(sorted(ALERT_STATUS_VALUES))),
            "ck_predictive_alerts_status_valid",
        ),
    )
    op.create_index(
        "ix_predictive_alerts_organisation_id", "predictive_alerts", ["organisation_id"]
    )
    op.create_index(
        "ix_predictive_alerts_type_status",
        "predictive_alerts",
        ["alert_type", "alert_status"],
    )

    # ── Row-level security ─────────────────────────────────────────────
    for table in (
        "exchange_opportunities",
        "conversion_predictions",
        "fulfilment_risk_assessments",
        "cost_estimates",
        "predictive_alerts",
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
        "predictive_alerts",
        "cost_estimates",
        "fulfilment_risk_assessments",
        "conversion_predictions",
        "exchange_opportunities",
    ):
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.drop_table("predictive_alerts")
    op.drop_table("cost_estimates")
    op.drop_table("fulfilment_risk_assessments")
    op.drop_table("conversion_predictions")
    op.drop_table("exchange_opportunities")
