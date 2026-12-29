"""Phase 4: Explainable industrial material matching engine.

Revision ID: 0016_explainable_matching
Revises: 0015_exchange_listings

Additive migration only. Adds PostGIS-backed facility and buyer delivery
locations, versioned scoring configuration, organisation cost assumptions,
immutable match runs/results/decisions, and RLS policies for tenant-owned tables.
"""

import json
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op
from app.db.geography import GEOGRAPHY_EXPRESSION, GeographyPoint

revision: str = "0016_explainable_matching"
down_revision: str | None = "0015_exchange_listings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_SCORING_WEIGHTS = {
    "evidence": 0.20,
    "quality": 0.20,
    "cost": 0.20,
    "distance": 0.15,
    "quantity": 0.10,
    "timing": 0.10,
    "delivery_constraints": 0.05,
}

DEFAULT_SCORING_ASSUMPTIONS = {
    "summary": (
        "Baseline commercial preferences for industrial by-product exchange. "
        "Weights are configurable, versioned commercial assumptions, not "
        "scientific or regulatory thresholds."
    ),
    "normalisation": (
        "Each component is normalised to [0, 1]; cost and distance are "
        "min-max normalised within the eligible cohort of the same run. "
        "When a component cannot be evaluated for any eligible candidate, "
        "its weight is excluded and remaining weights are renormalised."
    ),
    "timing_ideal_lead_days": 30,
    "run_ttl_hours": 24,
    "confidence_note": (
        "PostGIS ST_Distance returns straight-line great-circle distance; "
        "it is not a freight route distance or travel-time estimate."
    ),
}


def _rls(table_name: str) -> None:
    op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY {table_name}_select_isolation ON {table_name} "
        "FOR SELECT TO circuit_user "
        "USING (organisation_id = circuit_current_tenant_org_id())"
    )
    op.execute(
        f"CREATE POLICY {table_name}_insert_isolation ON {table_name} "
        "FOR INSERT TO circuit_user "
        "WITH CHECK (organisation_id = circuit_current_tenant_org_id())"
    )
    op.execute(
        f"CREATE POLICY {table_name}_update_isolation ON {table_name} "
        "FOR UPDATE TO circuit_user "
        "USING (organisation_id = circuit_current_tenant_org_id())"
    )
    op.execute(
        f"CREATE POLICY {table_name}_delete_isolation ON {table_name} "
        "FOR DELETE TO circuit_user "
        "USING (organisation_id = circuit_current_tenant_org_id())"
    )


def _drop_rls(table_name: str) -> None:
    for action in ("select", "insert", "update", "delete"):
        op.execute(
            f"DROP POLICY IF EXISTS {table_name}_{action}_isolation ON {table_name}"
        )
    op.execute(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY")


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # Module H: PostGIS-generated geography column on existing facilities.
    op.execute(
        "ALTER TABLE facilities ADD COLUMN location_geography geography(Point,4326) "
        f"GENERATED ALWAYS AS ({GEOGRAPHY_EXPRESSION}) STORED"
    )
    op.execute(
        "CREATE INDEX ix_facilities_location_geography ON facilities "
        "USING gist (location_geography)"
    )

    # Buyer/supplier delivery locations.
    op.create_table(
        "delivery_locations",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("state", sa.String(100), nullable=True),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column(
            "location_geography",
            GeographyPoint(),
            sa.Computed(GEOGRAPHY_EXPRESSION, persisted=True),
            nullable=True,
        ),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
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
            "length(trim(name)) > 0", name="ck_delivery_locations_name_not_blank"
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_delivery_locations_latitude_range"
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="ck_delivery_locations_longitude_range",
        ),
        sa.CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude IS NOT NULL AND longitude IS NOT NULL)",
            name="ck_delivery_locations_coordinates_paired",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_delivery_locations_organisation", "delivery_locations", ["organisation_id"]
    )
    op.create_index(
        "ix_delivery_locations_location_geography",
        "delivery_locations",
        ["location_geography"],
        postgresql_using="gist",
    )
    _rls("delivery_locations")

    # Additive listing columns.
    op.add_column(
        "supply_listings",
        sa.Column(
            "price_basis",
            sa.String(16),
            server_default=sa.text("'PER_TONNE'"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_supply_listings_price_basis",
        "supply_listings",
        "price_basis IN ('PER_TONNE','TOTAL')",
    )
    op.add_column(
        "demand_listings",
        sa.Column(
            "delivery_location_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("delivery_locations.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_demand_listings_delivery_location_id",
        "demand_listings",
        ["delivery_location_id"],
    )

    # Immutable, versioned scoring configuration (platform-global reference data).
    op.create_table(
        "match_scoring_configs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("config_version", sa.String(64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("weights", postgresql.JSONB(), nullable=False),
        sa.Column("assumptions", postgresql.JSONB(), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column(
            "created_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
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
        sa.CheckConstraint(
            "jsonb_typeof(weights) = 'object'",
            name="ck_match_scoring_configs_weights_object",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(assumptions) = 'object'",
            name="ck_match_scoring_configs_assumptions_object",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("config_version", name="uq_match_scoring_configs_version"),
    )
    op.get_bind().execute(
        sa.text(
            """
            INSERT INTO match_scoring_configs
                (config_version, description, weights, assumptions, is_active)
            VALUES
                (
                    'phase4.default.v1',
                    'Documented baseline commercial weights for explainable matching.',
                    CAST(:weights AS jsonb),
                    CAST(:assumptions AS jsonb),
                    true
                )
            """
        ),
        {
            "weights": json.dumps(DEFAULT_SCORING_WEIGHTS),
            "assumptions": json.dumps(DEFAULT_SCORING_ASSUMPTIONS),
        },
    )

    # Organisation cost assumptions.
    op.create_table(
        "match_cost_assumption_profiles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("freight_rate_per_tonne_km", sa.Numeric(20, 4), nullable=False),
        sa.Column("handling_cost_per_tonne", sa.Numeric(20, 2), nullable=False),
        sa.Column("tax_rate_percent", sa.Numeric(6, 2), nullable=False),
        sa.Column("supplier_contribution_per_tonne", sa.Numeric(20, 2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "created_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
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
        sa.CheckConstraint(
            "length(trim(name)) > 0", name="ck_match_cost_profiles_name_not_blank"
        ),
        sa.CheckConstraint(
            "freight_rate_per_tonne_km >= 0",
            name="ck_match_cost_profiles_freight_non_negative",
        ),
        sa.CheckConstraint(
            "handling_cost_per_tonne >= 0",
            name="ck_match_cost_profiles_handling_non_negative",
        ),
        sa.CheckConstraint(
            "tax_rate_percent >= 0 AND tax_rate_percent <= 100",
            name="ck_match_cost_profiles_tax_range",
        ),
        sa.CheckConstraint(
            "supplier_contribution_per_tonne >= 0",
            name="ck_match_cost_profiles_contribution_non_negative",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_match_cost_profiles_organisation",
        "match_cost_assumption_profiles",
        ["organisation_id"],
    )
    _rls("match_cost_assumption_profiles")

    # Immutable match runs.
    op.create_table(
        "match_runs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "requested_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "demand_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("demand_listings.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "supply_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("supply_listings.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("perspective", sa.String(16), nullable=False),
        sa.Column("match_version", sa.String(32), nullable=False),
        sa.Column(
            "scoring_config_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("match_scoring_configs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("scoring_config_version", sa.String(64), nullable=False),
        sa.Column(
            "status",
            sa.String(32),
            server_default=sa.text("'COMPLETED'"),
            nullable=False,
        ),
        sa.Column(
            "trigger", sa.String(32), server_default=sa.text("'MANUAL'"), nullable=False
        ),
        sa.Column(
            "supersedes_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("match_runs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "candidates_evaluated",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "eligible_count", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column(
            "ineligible_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "review_required_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("input_fingerprint", sa.String(64), nullable=False),
        sa.Column("assessment_fingerprint", sa.String(64), nullable=True),
        sa.Column("cost_assumptions", postgresql.JSONB(), nullable=True),
        sa.Column("filters", postgresql.JSONB(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidation_reason", sa.Text(), nullable=True),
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
            "status IN ('COMPLETED','FAILED','INVALIDATED','EXPIRED')",
            name="ck_match_runs_status",
        ),
        sa.CheckConstraint(
            "perspective IN ('BUYER','SELLER')", name="ck_match_runs_perspective"
        ),
        sa.CheckConstraint(
            "length(trim(match_version)) > 0", name="ck_match_runs_version_not_blank"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_match_runs_organisation_created",
        "match_runs",
        ["organisation_id", "created_at"],
    )
    _rls("match_runs")

    # Explainable match results.
    op.create_table(
        "match_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "match_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("match_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "supply_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("supply_listings.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "demand_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("demand_listings.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "material_profile_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("material_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "material_concept_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("material_concepts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "suitability_assessment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("material_application_suitability.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("assessment_version", sa.String(64), nullable=False),
        sa.Column("assessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("eligibility_status", sa.String(32), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("ranking_score", sa.Numeric(6, 3), nullable=True),
        sa.Column("ranking_components", postgresql.JSONB(), nullable=True),
        sa.Column(
            "positive_reasons",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "negative_reasons",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "missing_information",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "eligibility_checks",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "suitability_summary",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("delivered_cost", postgresql.JSONB(), nullable=True),
        sa.Column("distance_estimate", postgresql.JSONB(), nullable=True),
        sa.Column(
            "evidence_inspector",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "material_profile_snapshot",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "supply_listing_snapshot",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "demand_listing_snapshot",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("source_fingerprint", sa.String(64), nullable=False),
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidation_reason", sa.Text(), nullable=True),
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
            "eligibility_status IN ('ELIGIBLE','INELIGIBLE','REVIEW_REQUIRED')",
            name="ck_match_results_eligibility_status",
        ),
        sa.CheckConstraint(
            "rank IS NULL OR rank >= 1", name="ck_match_results_rank_positive"
        ),
        sa.CheckConstraint(
            "ranking_score IS NULL OR (ranking_score >= 0 AND ranking_score <= 100)",
            name="ck_match_results_score_range",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "match_run_id",
            "supply_listing_id",
            "demand_listing_id",
            name="uq_match_results_run_candidate",
        ),
    )
    op.create_index(
        "ix_match_results_run_rank", "match_results", ["match_run_id", "rank"]
    )
    op.create_index(
        "ix_match_results_organisation",
        "match_results",
        ["organisation_id", "created_at"],
    )
    _rls("match_results")

    # Append-only decisions.
    op.create_table(
        "match_decisions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "match_result_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("match_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("decision", sa.String(24), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("quote_reference", sa.String(128), nullable=True),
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
            "decision IN ('SAVED','DISMISSED','QUOTE_REQUESTED')",
            name="ck_match_decisions_type",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_match_decisions_organisation",
        "match_decisions",
        ["organisation_id", "created_at"],
    )
    op.create_index(
        "ix_match_decisions_result",
        "match_decisions",
        ["match_result_id", "created_at"],
    )
    _rls("match_decisions")


def downgrade() -> None:
    _drop_rls("match_decisions")
    _drop_rls("match_results")
    _drop_rls("match_runs")
    _drop_rls("match_cost_assumption_profiles")
    op.drop_table("match_decisions")
    op.drop_table("match_results")
    op.drop_table("match_runs")
    op.drop_table("match_cost_assumption_profiles")
    op.drop_table("match_scoring_configs")

    op.drop_index(
        "ix_demand_listings_delivery_location_id", table_name="demand_listings"
    )
    op.drop_column("demand_listings", "delivery_location_id")
    op.drop_constraint(
        "ck_supply_listings_price_basis", "supply_listings", type_="check"
    )
    op.drop_column("supply_listings", "price_basis")

    _drop_rls("delivery_locations")
    op.drop_table("delivery_locations")
    op.execute("DROP INDEX IF EXISTS ix_facilities_location_geography")
    op.execute("ALTER TABLE facilities DROP COLUMN IF EXISTS location_geography")
