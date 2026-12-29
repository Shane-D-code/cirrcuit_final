"""Phase 5: Quotations, negotiation and order management.

Adds quote requests, offer revisions, orders (with frozen commercial snapshots),
order status history and durable notification events/deliveries. All tenant-owned
tables carry ``organisation_id`` and are protected by PostgreSQL row-level
security policies.

Revision ID: 0017_commercial_txn
Revises: 0016_explainable_matching
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0017_commercial_txn"
down_revision: str | None = "0016_explainable_matching"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

QUOTE_REQUEST_STATUS_VALUES = ("DRAFT", "SUBMITTED", "EXPIRED", "CANCELLED", "AWARDED")
OFFER_STATUS_VALUES = (
    "DRAFT",
    "SUBMITTED",
    "ACCEPTED",
    "REJECTED",
    "WITHDRAWN",
    "EXPIRED",
    "SUPERSEDED",
)
ORDER_STATUS_VALUES = (
    "DRAFT",
    "OFFERED",
    "ACCEPTED",
    "SCHEDULED",
    "IN_TRANSIT",
    "DELIVERED",
    "RECEIVED",
    "CLOSED",
    "CANCELLED",
    "DISPUTED",
)
NOTIFICATION_TYPE_VALUES = (
    "QUOTE_RECEIVED",
    "OFFER_SUBMITTED",
    "COUNTEROFFER_RECEIVED",
    "OFFER_ACCEPTED",
    "OFFER_EXPIRED",
    "ORDER_CREATED",
    "ORDER_CANCELLED",
)
NOTIFICATION_STATUS_VALUES = ("PENDING", "SENT", "FAILED")

QUANTITY_UNIT_VALUES = ("TONNE", "KG", "CUBIC_METER", "LITRE", "BAG", "OTHER")


def _create_native_enums() -> None:
    enums = [
        ("quote_request_status", QUOTE_REQUEST_STATUS_VALUES),
        ("offer_status", OFFER_STATUS_VALUES),
        ("order_status", ORDER_STATUS_VALUES),
        ("notification_type", NOTIFICATION_TYPE_VALUES),
        ("notification_status", NOTIFICATION_STATUS_VALUES),
    ]
    for name, values in enums:
        postgresql.ENUM(*values, name=name, create_type=False).create(
            op.get_bind(), checkfirst=False
        )


def _drop_native_enums() -> None:
    for name in (
        "notification_status",
        "notification_type",
        "order_status",
        "offer_status",
        "quote_request_status",
    ):
        postgresql.ENUM(name=name, create_type=False).drop(
            op.get_bind(), checkfirst=False
        )


def _rls(table_name: str) -> None:
    op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {table_name}_select_isolation ON {table_name}
        FOR SELECT TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        """
    )
    op.execute(
        f"""
        CREATE POLICY {table_name}_insert_isolation ON {table_name}
        FOR INSERT TO circuit_user
        WITH CHECK (organisation_id = circuit_current_tenant_org_id())
        """
    )
    op.execute(
        f"""
        CREATE POLICY {table_name}_update_isolation ON {table_name}
        FOR UPDATE TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        """
    )
    op.execute(
        f"""
        CREATE POLICY {table_name}_delete_isolation ON {table_name}
        FOR DELETE TO circuit_user
        USING (organisation_id = circuit_current_tenant_org_id())
        """
    )


def _drop_rls(table_name: str) -> None:
    for action in ("select", "insert", "update", "delete"):
        op.execute(
            f"DROP POLICY IF EXISTS {table_name}_{action}_isolation ON {table_name}"
        )
    op.execute(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY")


def upgrade() -> None:
    _create_native_enums()

    # --- quote_requests ---
    op.create_table(
        "quote_requests",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="Buyer organisation requesting the quotation.",
        ),
        sa.Column(
            "seller_organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="Seller organisation being asked to quote.",
        ),
        sa.Column(
            "supply_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "supply_listings.id",
                name="fk_quote_requests_supply_listing_id_supply_listings",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "demand_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "demand_listings.id",
                name="fk_quote_requests_demand_listing_id_demand_listings",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "match_result_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "match_results.id",
                name="fk_quote_requests_match_result_id_match_results",
                ondelete="SET NULL",
            ),
            nullable=True,
            comment="Match result this quote request originated from.",
        ),
        sa.Column(
            "match_decision_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "match_decisions.id",
                name="fk_quote_requests_match_decision_id_match_decisions",
                ondelete="SET NULL",
            ),
            nullable=True,
            comment="Match decision (QUOTE_REQUESTED) that references this request.",
        ),
        sa.Column(
            "requested_quantity",
            sa.Numeric(20, 4),
            nullable=False,
        ),
        sa.Column(
            "quantity_unit",
            postgresql.ENUM(name="quantity_unit", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "target_price",
            sa.Numeric(20, 2),
            nullable=True,
        ),
        sa.Column(
            "currency",
            sa.String(3),
            nullable=False,
            server_default=sa.text("'INR'"),
        ),
        sa.Column(
            "delivery_terms",
            sa.Text(),
            nullable=False,
        ),
        sa.Column(
            "requested_delivery_date",
            sa.Date(),
            nullable=False,
        ),
        sa.Column(
            "additional_requirements",
            sa.Text(),
            nullable=True,
        ),
        sa.Column(
            "expiry_date",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="quote_request_status", create_type=False),
            nullable=False,
            server_default=sa.text("'DRAFT'::quote_request_status"),
        ),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
            comment="Optimistic concurrency version.",
        ),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            nullable=True,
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
        sa.CheckConstraint(
            "requested_quantity > 0",
            name="ck_quote_requests_requested_quantity_positive",
        ),
        sa.CheckConstraint(
            "target_price IS NULL OR target_price >= 0",
            name="ck_quote_requests_target_price_non_negative",
        ),
        sa.CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_quote_requests_currency_iso_3",
        ),
        sa.CheckConstraint(
            "expiry_date > created_at",
            name="ck_quote_requests_expiry_after_created",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_quote_requests_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["seller_organisation_id"],
            ["organisations.id"],
            name="fk_quote_requests_seller_org_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_quote_requests"),
    )
    op.create_index(
        "ix_quote_requests_organisation_id", "quote_requests", ["organisation_id"]
    )
    op.create_index(
        "ix_quote_requests_seller_organisation_id",
        "quote_requests",
        ["seller_organisation_id"],
    )
    op.create_index("ix_quote_requests_status", "quote_requests", ["status"])
    op.create_index(
        "ix_quote_requests_supply_listing_id", "quote_requests", ["supply_listing_id"]
    )
    op.create_index(
        "ix_quote_requests_demand_listing_id", "quote_requests", ["demand_listing_id"]
    )
    op.create_index("ix_quote_requests_expiry_date", "quote_requests", ["expiry_date"])
    op.create_index(
        "ux_quote_requests_submitted_one_per_match",
        "quote_requests",
        [
            "supply_listing_id",
            "demand_listing_id",
            "organisation_id",
            "seller_organisation_id",
        ],
        unique=True,
        postgresql_where=sa.text("status IN ('DRAFT','SUBMITTED')"),
    )

    _rls("quote_requests")

    # --- offer_revisions ---
    op.create_table(
        "offer_revisions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "quote_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "quote_requests.id",
                name="fk_offer_revisions_quote_request_id_quote_requests",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="Seller organisation that issued the offer.",
        ),
        sa.Column(
            "revision_number",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "supersedes_revision_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "offer_revisions.id",
                name="fk_offer_revisions_supersedes_id_offer_revisions",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="offer_status", create_type=False),
            nullable=False,
            server_default=sa.text("'DRAFT'::offer_status"),
        ),
        sa.Column(
            "material_price",
            sa.Numeric(20, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "quantity",
            sa.Numeric(20, 4),
            nullable=False,
        ),
        sa.Column(
            "unit",
            postgresql.ENUM(name="quantity_unit", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "freight",
            sa.Numeric(20, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "handling",
            sa.Numeric(20, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "taxes",
            sa.Numeric(20, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "supplier_contribution",
            sa.Numeric(20, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "total_estimated_price",
            sa.Numeric(20, 2),
            nullable=False,
        ),
        sa.Column(
            "currency",
            sa.String(3),
            nullable=False,
            server_default=sa.text("'INR'"),
        ),
        sa.Column(
            "delivery_terms",
            sa.Text(),
            nullable=True,
        ),
        sa.Column(
            "validity_days",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "additional_conditions",
            sa.Text(),
            nullable=True,
        ),
        sa.Column(
            "submitted_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "users.id",
                name="fk_offer_revisions_submitted_by_user_id_users",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "accepted_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "users.id",
                name="fk_offer_revisions_accepted_by_user_id_users",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "accepted_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
            comment="Optimistic concurrency version.",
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
        sa.CheckConstraint(
            "revision_number >= 1",
            name="ck_offer_revisions_revision_number_positive",
        ),
        sa.CheckConstraint(
            "quantity > 0",
            name="ck_offer_revisions_quantity_positive",
        ),
        sa.CheckConstraint(
            "material_price >= 0",
            name="ck_offer_revisions_material_price_non_negative",
        ),
        sa.CheckConstraint(
            "freight >= 0",
            name="ck_offer_revisions_freight_non_negative",
        ),
        sa.CheckConstraint(
            "handling >= 0",
            name="ck_offer_revisions_handling_non_negative",
        ),
        sa.CheckConstraint(
            "taxes >= 0",
            name="ck_offer_revisions_taxes_non_negative",
        ),
        sa.CheckConstraint(
            "supplier_contribution >= 0",
            name="ck_offer_revisions_contribution_non_negative",
        ),
        sa.CheckConstraint(
            "total_estimated_price >= 0",
            name="ck_offer_revisions_total_price_non_negative",
        ),
        sa.CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_offer_revisions_currency_iso_3",
        ),
        sa.CheckConstraint(
            "validity_days IS NULL OR validity_days > 0",
            name="ck_offer_revisions_validity_days_positive",
        ),
        sa.CheckConstraint(
            "expires_at IS NULL OR expires_at > created_at",
            name="ck_offer_revisions_expiry_after_created",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_offer_revisions_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_offer_revisions"),
        sa.UniqueConstraint(
            "quote_request_id",
            "revision_number",
            name="uq_offer_revisions_quote_request_revision",
        ),
    )
    op.create_index(
        "ix_offer_revisions_quote_request_id",
        "offer_revisions",
        ["quote_request_id"],
    )
    op.create_index(
        "ix_offer_revisions_organisation_id",
        "offer_revisions",
        ["organisation_id"],
    )
    op.create_index("ix_offer_revisions_status", "offer_revisions", ["status"])
    op.create_index(
        "ux_offer_revisions_one_submitted_per_quote_request",
        "offer_revisions",
        ["quote_request_id"],
        unique=True,
        postgresql_where=sa.text("status = 'SUBMITTED'"),
    )

    _rls("offer_revisions")

    # --- orders ---
    op.create_table(
        "orders",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="Buyer organisation owning the order (tenant scoping).",
        ),
        sa.Column(
            "buyer_organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "seller_organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "quote_request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "quote_requests.id",
                name="fk_orders_quote_request_id_quote_requests",
                ondelete="RESTRICT",
            ),
            nullable=True,
        ),
        sa.Column(
            "offer_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "offer_revisions.id",
                name="fk_orders_offer_id_offer_revisions",
                ondelete="RESTRICT",
            ),
            nullable=True,
            unique=True,
            comment="Accepted offer revision. Unique so exactly one order per offer.",
        ),
        sa.Column(
            "offer_revision_number",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "supply_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "supply_listings.id",
                name="fk_orders_supply_listing_id_supply_listings",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "demand_listing_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "demand_listings.id",
                name="fk_orders_demand_listing_id_demand_listings",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "material_profile_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "material_profiles.id",
                name="fk_orders_material_profile_id_material_profiles",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "material_profile_version",
            sa.String(64),
            nullable=False,
        ),
        sa.Column(
            "assessment_snapshot",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "evidence_references",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "compliance_references",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "quantity",
            sa.Numeric(20, 4),
            nullable=False,
        ),
        sa.Column(
            "quantity_unit",
            postgresql.ENUM(name="quantity_unit", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "price_breakdown",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "delivery_terms",
            sa.Text(),
            nullable=False,
        ),
        sa.Column(
            "requested_delivery_date",
            sa.Date(),
            nullable=False,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="order_status", create_type=False),
            nullable=False,
            server_default=sa.text("'ACCEPTED'::order_status"),
        ),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
            comment="Optimistic concurrency version.",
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
        sa.CheckConstraint(
            "quantity > 0",
            name="ck_orders_quantity_positive",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_orders_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["buyer_organisation_id"],
            ["organisations.id"],
            name="fk_orders_buyer_org_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["seller_organisation_id"],
            ["organisations.id"],
            name="fk_orders_seller_org_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_orders"),
    )
    op.create_index("ix_orders_organisation_id", "orders", ["organisation_id"])
    op.create_index(
        "ix_orders_buyer_organisation_id", "orders", ["buyer_organisation_id"]
    )
    op.create_index(
        "ix_orders_seller_organisation_id", "orders", ["seller_organisation_id"]
    )
    op.create_index("ix_orders_status", "orders", ["status"])
    op.create_index("ix_orders_created_at", "orders", ["created_at"])

    _rls("orders")

    # --- order_status_history ---
    op.create_table(
        "order_status_history",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "orders.id",
                name="fk_order_status_history_order_id_orders",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "from_status",
            sa.String(32),
            nullable=True,
        ),
        sa.Column(
            "to_status",
            sa.String(32),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "users.id",
                name="fk_order_status_history_actor_user_id_users",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "actor_organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "organisations.id",
                name="fk_order_status_history_actor_org_id_organisations",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "action",
            sa.String(100),
            nullable=False,
        ),
        sa.Column(
            "metadata",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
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
            name="fk_order_status_history_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_order_status_history"),
    )
    op.create_index(
        "ix_order_status_history_order_id", "order_status_history", ["order_id"]
    )
    op.create_index(
        "ix_order_status_history_org_created",
        "order_status_history",
        ["organisation_id", "created_at"],
    )

    _rls("order_status_history")

    # --- notification_events ---
    op.create_table(
        "notification_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            comment="Recipient organisation.",
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "users.id",
                name="fk_notification_events_actor_user_id_users",
                ondelete="SET NULL",
            ),
            nullable=True,
        ),
        sa.Column(
            "actor_organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "organisations.id",
                name="fk_notification_events_actor_org_id_organisations",
                ondelete="RESTRICT",
            ),
            nullable=False,
        ),
        sa.Column(
            "type",
            postgresql.ENUM(name="notification_type", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "entity_type",
            sa.String(80),
            nullable=False,
        ),
        sa.Column(
            "entity_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "payload",
            postgresql.JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="notification_status", create_type=False),
            nullable=False,
            server_default=sa.text("'PENDING'::notification_status"),
        ),
        sa.Column(
            "attempts",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "max_attempts",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("5"),
        ),
        sa.Column(
            "last_error",
            sa.Text(),
            nullable=True,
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
        sa.Column(
            "sent_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_notification_events_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notification_events"),
    )
    op.create_index(
        "ix_notification_events_org_created",
        "notification_events",
        ["organisation_id", "created_at"],
    )
    op.create_index("ix_notification_events_status", "notification_events", ["status"])
    op.create_index(
        "ix_notification_events_entity",
        "notification_events",
        ["entity_type", "entity_id"],
    )

    _rls("notification_events")

    # --- notification_deliveries ---
    op.create_table(
        "notification_deliveries",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "notification_event_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey(
                "notification_events.id",
                name="fk_notification_deliveries_event_id_notification_events",
                ondelete="CASCADE",
            ),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "channel",
            sa.String(32),
            nullable=False,
            server_default=sa.text("'in_app'"),
        ),
        sa.Column(
            "attempt_no",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "status",
            sa.String(16),
            nullable=False,
            server_default=sa.text("'sent'"),
        ),
        sa.Column(
            "error",
            sa.Text(),
            nullable=True,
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
            name="fk_notification_deliveries_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notification_deliveries"),
        sa.UniqueConstraint(
            "notification_event_id",
            "channel",
            "attempt_no",
            name="uq_notification_deliveries_event_channel_attempt",
        ),
    )
    op.create_index(
        "ix_notification_deliveries_event_id",
        "notification_deliveries",
        ["notification_event_id"],
    )

    _rls("notification_deliveries")


def downgrade() -> None:
    _drop_rls("notification_deliveries")
    _drop_rls("notification_events")
    _drop_rls("order_status_history")
    _drop_rls("orders")
    _drop_rls("offer_revisions")
    _drop_rls("quote_requests")

    op.drop_table("notification_deliveries")
    op.drop_table("notification_events")
    op.drop_table("order_status_history")
    op.drop_table("orders")
    op.drop_table("offer_revisions")
    op.drop_table("quote_requests")

    _drop_native_enums()
