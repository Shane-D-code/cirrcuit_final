"""Exchange and industrial workflow policy integration (Phase 8, Milestone 8E).

Adds regulatory integration columns to existing exchange tables:

- supply_listings: regulatory_requirements, regulatory_status, regulatory_assessment_id
- demand_listings: regulatory_requirements, regulatory_status, regulatory_assessment_id
- match_results: regulatory_status, regulatory_requirements, regulatory_assessment_id
- quote_requests: regulatory_requirements, regulatory_status, regulatory_assessment_id
- orders: regulatory_requirements, regulatory_status, regulatory_assessment_id
- shipments: regulatory_requirements, regulatory_status, regulatory_assessment_id, transporter_permit_valid

These columns preserve regulatory context (assessment snapshots, obligation
versions, rule versions) at the point of listing publication, matching, quote
creation, order acceptance and shipment dispatch. Historical assessments remain
available; missing information never silently passes.

Revision: 0032_exchange_policy
Down revision: 0031_change_intelligence
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0032_exchange_policy"
down_revision: str | None = "0031_change_intelligence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # ── supply_listings ────────────────────────────────────────────────
    op.add_column(
        "supply_listings",
        sa.Column(
            "regulatory_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "supply_listings",
        sa.Column(
            "regulatory_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
    )
    op.add_column(
        "supply_listings",
        sa.Column(
            "regulatory_assessment_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_supply_listings_regulatory_status",
        "supply_listings",
        ["regulatory_status"],
    )
    op.create_foreign_key(
        "fk_supply_listing_reg_assess_compliance_assessments",
        "supply_listings",
        "compliance_assessments",
        ["regulatory_assessment_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # ── demand_listings ────────────────────────────────────────────────
    op.add_column(
        "demand_listings",
        sa.Column(
            "regulatory_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "demand_listings",
        sa.Column(
            "regulatory_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
    )
    op.add_column(
        "demand_listings",
        sa.Column(
            "regulatory_assessment_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_demand_listings_regulatory_status",
        "demand_listings",
        ["regulatory_status"],
    )
    op.create_foreign_key(
        "fk_demand_listing_reg_assess_compliance_assessments",
        "demand_listings",
        "compliance_assessments",
        ["regulatory_assessment_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # ── match_results ──────────────────────────────────────────────────
    op.add_column(
        "match_results",
        sa.Column(
            "regulatory_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
    )
    op.add_column(
        "match_results",
        sa.Column(
            "regulatory_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "match_results",
        sa.Column(
            "regulatory_assessment_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_match_results_regulatory_status",
        "match_results",
        ["regulatory_status"],
    )
    op.create_foreign_key(
        "fk_match_result_reg_assess_compliance_assessments",
        "match_results",
        "compliance_assessments",
        ["regulatory_assessment_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # ── quote_requests ─────────────────────────────────────────────────
    op.add_column(
        "quote_requests",
        sa.Column(
            "regulatory_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "quote_requests",
        sa.Column(
            "regulatory_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
    )
    op.add_column(
        "quote_requests",
        sa.Column(
            "regulatory_assessment_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_quote_requests_regulatory_status",
        "quote_requests",
        ["regulatory_status"],
    )
    op.create_foreign_key(
        "fk_quote_request_reg_assess_compliance_assessments",
        "quote_requests",
        "compliance_assessments",
        ["regulatory_assessment_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # ── orders ─────────────────────────────────────────────────────────
    op.add_column(
        "orders",
        sa.Column(
            "regulatory_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "regulatory_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "regulatory_assessment_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_orders_regulatory_status",
        "orders",
        ["regulatory_status"],
    )
    op.create_foreign_key(
        "fk_order_reg_assess_compliance_assessments",
        "orders",
        "compliance_assessments",
        ["regulatory_assessment_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # ── shipments ──────────────────────────────────────────────────────
    op.add_column(
        "shipments",
        sa.Column(
            "regulatory_requirements",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "shipments",
        sa.Column(
            "regulatory_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'REQUIRES_REVIEW'"),
        ),
    )
    op.add_column(
        "shipments",
        sa.Column(
            "regulatory_assessment_id",
            sa.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.add_column(
        "shipments",
        sa.Column(
            "transporter_permit_valid",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_index(
        "ix_shipments_regulatory_status",
        "shipments",
        ["regulatory_status"],
    )
    op.create_index(
        "ix_shipments_transporter_permit_valid",
        "shipments",
        ["transporter_permit_valid"],
    )
    op.create_foreign_key(
        "fk_shipment_reg_assess_compliance_assessments",
        "shipments",
        "compliance_assessments",
        ["regulatory_assessment_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_shipment_reg_assess_compliance_assessments",
        "shipments",
        type_="foreignkey",
    )
    op.drop_index("ix_shipments_transporter_permit_valid", table_name="shipments")
    op.drop_index("ix_shipments_regulatory_status", table_name="shipments")
    op.drop_column("shipments", "transporter_permit_valid")
    op.drop_column("shipments", "regulatory_assessment_id")
    op.drop_column("shipments", "regulatory_status")
    op.drop_column("shipments", "regulatory_requirements")

    op.drop_constraint(
        "fk_order_reg_assess_compliance_assessments",
        "orders",
        type_="foreignkey",
    )
    op.drop_index("ix_orders_regulatory_status", table_name="orders")
    op.drop_column("orders", "regulatory_assessment_id")
    op.drop_column("orders", "regulatory_status")
    op.drop_column("orders", "regulatory_requirements")

    op.drop_constraint(
        "fk_quote_request_reg_assess_compliance_assessments",
        "quote_requests",
        type_="foreignkey",
    )
    op.drop_index("ix_quote_requests_regulatory_status", table_name="quote_requests")
    op.drop_column("quote_requests", "regulatory_assessment_id")
    op.drop_column("quote_requests", "regulatory_status")
    op.drop_column("quote_requests", "regulatory_requirements")

    op.drop_constraint(
        "fk_match_result_reg_assess_compliance_assessments",
        "match_results",
        type_="foreignkey",
    )
    op.drop_index("ix_match_results_regulatory_status", table_name="match_results")
    op.drop_column("match_results", "regulatory_assessment_id")
    op.drop_column("match_results", "regulatory_status")
    op.drop_column("match_results", "regulatory_requirements")

    op.drop_constraint(
        "fk_demand_listing_reg_assess_compliance_assessments",
        "demand_listings",
        type_="foreignkey",
    )
    op.drop_index("ix_demand_listings_regulatory_status", table_name="demand_listings")
    op.drop_column("demand_listings", "regulatory_assessment_id")
    op.drop_column("demand_listings", "regulatory_status")
    op.drop_column("demand_listings", "regulatory_requirements")

    op.drop_constraint(
        "fk_supply_listing_reg_assess_compliance_assessments",
        "supply_listings",
        type_="foreignkey",
    )
    op.drop_index("ix_supply_listings_regulatory_status", table_name="supply_listings")
    op.drop_column("supply_listings", "regulatory_assessment_id")
    op.drop_column("supply_listings", "regulatory_status")
    op.drop_column("supply_listings", "regulatory_requirements")
