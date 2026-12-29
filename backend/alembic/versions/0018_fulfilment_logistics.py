"""Phase 6: Industrial logistics, shipments and traceability.

Adds transporter management (transporters, permits, service areas, vehicles,
rate cards), shipment and load management, append-only chain-of-custody events
with a tamper-evident hash chain, buyer receipts, disputes, and environmental
impact records. All tenant-owned tables carry ``organisation_id`` (or
``actor_organisation_id`` for custody events) and are protected by PostgreSQL
row-level security policies.

The ``custody_events`` table is append-only: database triggers reject UPDATE and
DELETE. Corrections are recorded as new events.

Revision ID: 0018_fulfilment_logistics
Revises: 0017_commercial_txn
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op
from app.db.geography import GeographyPolygon

# revision identifiers, used by Alembic.
revision: str = "0018_fulfilment_logistics"
down_revision: str | None = "0017_commercial_txn"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TRANSPORTER_STATUS_VALUES = ("PENDING", "VERIFIED", "SUSPENDED", "REVOKED")
VEHICLE_TYPE_VALUES = (
    "RIGID",
    "ARTICULATED",
    "TANKER",
    "FLATBED",
    "CONTAINER",
    "OTHER",
)
VEHICLE_STATUS_VALUES = ("ACTIVE", "MAINTENANCE", "RETIRED")
SHIPMENT_STATUS_VALUES = (
    "DRAFT",
    "SCHEDULED",
    "DISPATCHED",
    "IN_TRANSIT",
    "DELIVERED",
    "PARTIALLY_DELIVERED",
    "CANCELLED",
    "EXCEPTION",
)
LOAD_STATUS_VALUES = (
    "DRAFT",
    "DISPATCHED",
    "IN_TRANSIT",
    "DELIVERED",
    "RECEIVED",
    "REJECTED",
    "EXCEPTION",
)
CUSTODY_EVENT_TYPE_VALUES = (
    "ORDER_CREATED",
    "ORDER_ACCEPTED",
    "SHIPMENT_CREATED",
    "SHIPMENT_SCHEDULED",
    "SHIPMENT_DISPATCHED",
    "SHIPMENT_IN_TRANSIT",
    "SHIPMENT_DELIVERED",
    "SHIPMENT_CANCELLED",
    "LOAD_DISPATCHED",
    "LOAD_IN_TRANSIT",
    "LOAD_DELIVERED",
    "LOAD_RECEIVED",
    "CUSTODY_TRANSFER",
    "DISCREPANCY_REPORTED",
)
RECEIPT_STATUS_VALUES = ("CONFIRMED", "PARTIAL_ACCEPT", "REJECTED", "DISPUTED")
DISPUTE_CATEGORY_VALUES = (
    "WEIGHT_DISCREPANCY",
    "QUALITY_DISCREPANCY",
    "DAMAGE",
    "LATE_DELIVERY",
    "MISSING_DOCUMENT",
    "OTHER",
)
DISPUTE_STATUS_VALUES = ("OPEN", "IN_REVIEW", "RESOLVED", "REJECTED", "CLOSED")
IMPACT_TYPE_VALUES = (
    "ACTUAL_ACCEPTED_QTY",
    "ESTIMATED_DIVERSION",
    "MODELLED_EMISSIONS_IMPACT",
    "VERIFIED_EMISSIONS_REDUCTION",
)
QUANTITY_UNIT_VALUES = ("TONNE", "KG", "CUBIC_METER", "LITRE", "BAG", "OTHER")
PERMIT_TYPE_VALUES = (
    "WASTE_CARRIER",
    "WASTE_BROKER",
    "ENVIRONMENTAL_PERMIT",
    "DISCHARGE_CONSENT",
    "AIR_QUALITY_PERMIT",
    "HAZARDOUS_MATERIALS",
    "TRANSPORT_LICENCE",
    "PLANNING_PERMISSION",
    "OTHER",
)
PERMIT_REVIEW_STATUS_VALUES = (
    "PENDING",
    "UNDER_REVIEW",
    "APPROVED",
    "REJECTED",
    "EXPIRED",
)

# Creation order respects foreign-key dependencies (disputes before
# buyer_receipts, which references disputes.id). Drop order is the reverse.
CREATE_ORDER = [
    "transporters",
    "transporter_permits",
    "service_areas",
    "vehicles",
    "rate_cards",
    "shipments",
    "loads",
    "custody_events",
    "disputes",
    "buyer_receipts",
    "environmental_impacts",
]

# Tables scoped to the owning organisation via ``organisation_id``.
ORG_TABLES = (
    "transporters",
    "transporter_permits",
    "service_areas",
    "vehicles",
    "rate_cards",
    "shipments",
    "loads",
    "environmental_impacts",
)


def _create_native_enums() -> None:
    enums = [
        ("transporter_status", TRANSPORTER_STATUS_VALUES),
        ("vehicle_type", VEHICLE_TYPE_VALUES),
        ("vehicle_status", VEHICLE_STATUS_VALUES),
        ("shipment_status", SHIPMENT_STATUS_VALUES),
        ("load_status", LOAD_STATUS_VALUES),
        ("custody_event_type", CUSTODY_EVENT_TYPE_VALUES),
        ("buyer_receipt_status", RECEIPT_STATUS_VALUES),
        ("dispute_category", DISPUTE_CATEGORY_VALUES),
        ("dispute_status", DISPUTE_STATUS_VALUES),
        ("impact_type", IMPACT_TYPE_VALUES),
        ("shipment_quantity_unit", QUANTITY_UNIT_VALUES),
        ("load_quantity_unit", QUANTITY_UNIT_VALUES),
        ("transporter_permit_type", PERMIT_TYPE_VALUES),
        ("transporter_permit_review_status", PERMIT_REVIEW_STATUS_VALUES),
    ]
    for name, values in enums:
        postgresql.ENUM(*values, name=name, create_type=False).create(
            op.get_bind(), checkfirst=False
        )


def _drop_native_enums() -> None:
    for name in (
        "transporter_permit_review_status",
        "transporter_permit_type",
        "load_quantity_unit",
        "shipment_quantity_unit",
        "impact_type",
        "dispute_status",
        "dispute_category",
        "buyer_receipt_status",
        "custody_event_type",
        "load_status",
        "shipment_status",
        "vehicle_status",
        "vehicle_type",
        "transporter_status",
    ):
        postgresql.ENUM(name=name, create_type=False).drop(
            op.get_bind(), checkfirst=False
        )


def _rls(table_name: str, org_column: str = "organisation_id") -> None:
    op.execute(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY {table_name}_select_isolation ON {table_name}
        FOR SELECT TO circuit_user
        USING ({org_column} = circuit_current_tenant_org_id())
        """
    )
    op.execute(
        f"""
        CREATE POLICY {table_name}_insert_isolation ON {table_name}
        FOR INSERT TO circuit_user
        WITH CHECK ({org_column} = circuit_current_tenant_org_id())
        """
    )
    op.execute(
        f"""
        CREATE POLICY {table_name}_update_isolation ON {table_name}
        FOR UPDATE TO circuit_user
        USING ({org_column} = circuit_current_tenant_org_id())
        """
    )
    op.execute(
        f"""
        CREATE POLICY {table_name}_delete_isolation ON {table_name}
        FOR DELETE TO circuit_user
        USING ({org_column} = circuit_current_tenant_org_id())
        """
    )


def _drop_rls(table_name: str) -> None:
    for action in ("select", "insert", "update", "delete"):
        op.execute(
            f"DROP POLICY IF EXISTS {table_name}_{action}_isolation ON {table_name}"
        )
    op.execute(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY")


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    _create_native_enums()

    # ------------------------------------------------------------------
    # transporters
    # ------------------------------------------------------------------
    op.create_table(
        "transporters",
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
            "status",
            sa.String(32),
            nullable=False,
            server_default=sa.text("'PENDING'::varchar"),
        ),
        sa.Column(
            "verification_status",
            sa.String(32),
            nullable=False,
            server_default=sa.text("'DRAFT'::varchar"),
        ),
        sa.Column("contact_name", sa.String(160), nullable=True),
        sa.Column("contact_email", sa.String(320), nullable=True),
        sa.Column("contact_phone", sa.String(50), nullable=True),
        sa.Column("contact_address", sa.Text(), nullable=True),
        sa.Column("operating_radius_km", sa.Float(), nullable=True),
        sa.Column(
            "preferred_vehicle_types", postgresql.ARRAY(sa.String(32)), nullable=True
        ),
        sa.Column("notes", sa.Text(), nullable=True),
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
            "verification_status IN ('DRAFT','SUBMITTED','UNDER_REVIEW','VERIFIED','REJECTED','SUSPENDED')",
            name="ck_transporters_verification_status",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','VERIFIED','SUSPENDED','REVOKED')",
            name="ck_transporters_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organisation_id", name="uq_transporters_organisation_id"),
    )
    op.create_index(
        "ix_transporters_organisation_id", "transporters", ["organisation_id"]
    )
    op.create_index("ix_transporters_status", "transporters", ["status"])

    # ------------------------------------------------------------------
    # transporter_permits
    # ------------------------------------------------------------------
    op.create_table(
        "transporter_permits",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "transporter_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transporters.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "permit_type",
            postgresql.ENUM(
                name="transporter_permit_type",
                create_type=False,
                values_callable=lambda enum_class: PERMIT_TYPE_VALUES,
            ),
            nullable=False,
        ),
        sa.Column("permit_reference", sa.String(255), nullable=False),
        sa.Column("issuing_authority", sa.String(255), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("expiry_date", sa.Date(), nullable=False),
        sa.Column(
            "supporting_document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("industrial_documents.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "review_status",
            postgresql.ENUM(
                name="transporter_permit_review_status",
                create_type=False,
                values_callable=lambda enum_class: PERMIT_REVIEW_STATUS_VALUES,
            ),
            nullable=False,
            server_default=sa.text("'PENDING'::transporter_permit_review_status"),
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
            "expiry_date > issue_date", name="ck_transporter_permits_expiry_after_issue"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_transporter_permits_transporter_id",
        "transporter_permits",
        ["transporter_id"],
    )
    op.create_index(
        "ix_transporter_permits_organisation_id",
        "transporter_permits",
        ["organisation_id"],
    )
    op.create_index(
        "ix_transporter_permits_permit_type", "transporter_permits", ["permit_type"]
    )
    op.create_index(
        "ix_transporter_permits_expiry_date", "transporter_permits", ["expiry_date"]
    )
    op.create_index(
        "ix_transporter_permits_review_status", "transporter_permits", ["review_status"]
    )

    # ------------------------------------------------------------------
    # service_areas
    # ------------------------------------------------------------------
    op.create_table(
        "service_areas",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "transporter_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transporters.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column(
            "boundary_geography",
            GeographyPolygon(),
            nullable=True,
        ),
        sa.Column("countries", postgresql.ARRAY(sa.String(2)), nullable=True),
        sa.Column("states", postgresql.ARRAY(sa.String(100)), nullable=True),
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
            "length(trim(name)) > 0", name="ck_service_areas_name_not_blank"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_service_areas_transporter_id", "service_areas", ["transporter_id"]
    )
    op.create_index(
        "ix_service_areas_organisation_id", "service_areas", ["organisation_id"]
    )
    op.create_index(
        "ix_service_areas_boundary_geography",
        "service_areas",
        ["boundary_geography"],
        postgresql_using="gist",
    )

    # ------------------------------------------------------------------
    # vehicles
    # ------------------------------------------------------------------
    op.create_table(
        "vehicles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "transporter_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transporters.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("vehicle_identifier", sa.String(50), nullable=False),
        sa.Column(
            "vehicle_type",
            postgresql.ENUM(
                name="vehicle_type",
                create_type=False,
                values_callable=lambda enum_class: VEHICLE_TYPE_VALUES,
            ),
            nullable=False,
        ),
        sa.Column(
            "capacity_weight_tonnes",
            sa.Numeric(20, 4),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "capacity_volume_cubic_meters",
            sa.Numeric(20, 4),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "status",
            sa.String(32),
            nullable=False,
            server_default=sa.text("'ACTIVE'::varchar"),
        ),
        sa.Column("driver_name", sa.String(160), nullable=True),
        sa.Column("driver_licence", sa.String(100), nullable=True),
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
            "capacity_weight_tonnes >= 0",
            name="ck_vehicles_capacity_weight_non_negative",
        ),
        sa.CheckConstraint(
            "capacity_volume_cubic_meters >= 0",
            name="ck_vehicles_capacity_volume_non_negative",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE','MAINTENANCE','RETIRED')", name="ck_vehicles_status"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "vehicle_identifier", name="uq_vehicles_vehicle_identifier"
        ),
    )
    op.create_index("ix_vehicles_transporter_id", "vehicles", ["transporter_id"])
    op.create_index("ix_vehicles_organisation_id", "vehicles", ["organisation_id"])
    op.create_index(
        "ix_vehicles_vehicle_identifier",
        "vehicles",
        ["vehicle_identifier"],
        unique=True,
    )
    op.create_index("ix_vehicles_status", "vehicles", ["status"])

    # ------------------------------------------------------------------
    # rate_cards
    # ------------------------------------------------------------------
    op.create_table(
        "rate_cards",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "transporter_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transporters.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("origin_zone", sa.String(100), nullable=True),
        sa.Column("destination_zone", sa.String(100), nullable=True),
        sa.Column(
            "rate_per_tonne_km",
            sa.Numeric(20, 4),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "minimum_charge",
            sa.Numeric(20, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "currency", sa.String(3), nullable=False, server_default=sa.text("'INR'")
        ),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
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
            "rate_per_tonne_km >= 0", name="ck_rate_cards_rate_non_negative"
        ),
        sa.CheckConstraint(
            "minimum_charge >= 0", name="ck_rate_cards_minimum_charge_non_negative"
        ),
        sa.CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="ck_rate_cards_effective_to_after_from",
        ),
        sa.CheckConstraint(
            "length(trim(currency)) = 3", name="ck_rate_cards_currency_iso_3"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rate_cards_transporter_id", "rate_cards", ["transporter_id"])
    op.create_index("ix_rate_cards_organisation_id", "rate_cards", ["organisation_id"])
    op.create_index("ix_rate_cards_origin_zone", "rate_cards", ["origin_zone"])
    op.create_index(
        "ix_rate_cards_destination_zone", "rate_cards", ["destination_zone"]
    )

    # ------------------------------------------------------------------
    # shipments (belongs to an accepted order)
    # ------------------------------------------------------------------
    op.create_table(
        "shipments",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "transporter_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transporters.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "pickup_facility_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("facilities.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "delivery_facility_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("facilities.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("pickup_location_reference", sa.String(255), nullable=True),
        sa.Column("delivery_location_reference", sa.String(255), nullable=True),
        sa.Column("planned_dispatch_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("planned_delivery_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            postgresql.ENUM(
                name="shipment_status",
                create_type=False,
                values_callable=lambda enum_class: SHIPMENT_STATUS_VALUES,
            ),
            nullable=False,
            server_default=sa.text("'DRAFT'::shipment_status"),
        ),
        sa.Column("total_expected_quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column(
            "quantity_unit",
            postgresql.ENUM(
                name="shipment_quantity_unit",
                create_type=False,
                values_callable=lambda enum_class: QUANTITY_UNIT_VALUES,
            ),
            nullable=False,
        ),
        sa.Column(
            "transport_documents",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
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
            "total_expected_quantity > 0",
            name="ck_shipments_total_expected_quantity_positive",
        ),
        sa.CheckConstraint(
            "planned_delivery_at IS NULL OR planned_dispatch_at IS NULL OR "
            "planned_delivery_at >= planned_dispatch_at",
            name="ck_shipments_delivery_after_dispatch",
        ),
        sa.CheckConstraint(
            "status IN ('DRAFT','SCHEDULED','DISPATCHED','IN_TRANSIT','DELIVERED',"
            "'PARTIALLY_DELIVERED','CANCELLED','EXCEPTION')",
            name="ck_shipments_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_shipments_order_id", "shipments", ["order_id"])
    op.create_index("ix_shipments_organisation_id", "shipments", ["organisation_id"])
    op.create_index("ix_shipments_transporter_id", "shipments", ["transporter_id"])
    op.create_index(
        "ix_shipments_pickup_facility_id", "shipments", ["pickup_facility_id"]
    )
    op.create_index(
        "ix_shipments_delivery_facility_id", "shipments", ["delivery_facility_id"]
    )
    op.create_index("ix_shipments_status", "shipments", ["status"])
    op.create_index("ix_shipments_created_at", "shipments", ["created_at"])

    # ------------------------------------------------------------------
    # loads
    # ------------------------------------------------------------------
    op.create_table(
        "loads",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "shipment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("shipments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("load_identifier", sa.String(100), nullable=False),
        sa.Column(
            "vehicle_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("vehicles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("driver_reference", sa.String(255), nullable=True),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dispatch_weight", sa.Numeric(20, 4), nullable=True),
        sa.Column("received_weight", sa.Numeric(20, 4), nullable=True),
        sa.Column(
            "quantity_unit",
            postgresql.ENUM(
                name="load_quantity_unit",
                create_type=False,
                values_callable=lambda enum_class: QUANTITY_UNIT_VALUES,
            ),
            nullable=False,
        ),
        sa.Column(
            "weighbridge_document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("industrial_documents.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "proof_of_delivery_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("industrial_documents.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(
                name="load_status",
                create_type=False,
                values_callable=lambda enum_class: LOAD_STATUS_VALUES,
            ),
            nullable=False,
            server_default=sa.text("'DRAFT'::load_status"),
        ),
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
            "dispatch_weight > 0", name="ck_loads_dispatch_weight_positive"
        ),
        sa.CheckConstraint(
            "received_weight IS NULL OR received_weight <= dispatch_weight",
            name="ck_loads_received_weight_not_exceed_dispatch",
        ),
        sa.CheckConstraint(
            "delivered_at IS NULL OR dispatched_at IS NULL OR "
            "delivered_at >= dispatched_at",
            name="ck_loads_delivery_after_dispatch",
        ),
        sa.CheckConstraint(
            "status IN ('DRAFT','DISPATCHED','IN_TRANSIT','DELIVERED',"
            "'RECEIVED','REJECTED','EXCEPTION')",
            name="ck_loads_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_loads_shipment_id", "loads", ["shipment_id"])
    op.create_index("ix_loads_organisation_id", "loads", ["organisation_id"])
    op.create_index("ix_loads_vehicle_id", "loads", ["vehicle_id"])
    op.create_index("ix_loads_load_identifier", "loads", ["load_identifier"])
    op.create_index("ix_loads_status", "loads", ["status"])

    # ------------------------------------------------------------------
    # custody_events (append-only, hash-chained)
    # ------------------------------------------------------------------
    op.create_table(
        "custody_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "shipment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("shipments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "load_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("loads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "event_type",
            postgresql.ENUM(
                name="custody_event_type",
                create_type=False,
                values_callable=lambda enum_class: CUSTODY_EVENT_TYPE_VALUES,
            ),
            nullable=False,
        ),
        sa.Column(
            "actor_organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "facility_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("facilities.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location_reference", sa.String(255), nullable=True),
        sa.Column("document_reference", sa.String(255), nullable=True),
        sa.Column("previous_event_hash", sa.String(64), nullable=False),
        sa.Column("current_event_hash", sa.String(64), nullable=False),
        sa.Column(
            "event_metadata",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "current_event_hash", name="uq_custody_events_current_hash"
        ),
    )
    op.create_index(
        "ix_custody_events_shipment_occurred",
        "custody_events",
        ["shipment_id", "occurred_at"],
    )
    op.create_index(
        "ix_custody_events_order_occurred",
        "custody_events",
        ["order_id", "occurred_at"],
    )
    op.create_index("ix_custody_events_event_type", "custody_events", ["event_type"])
    op.create_index(
        "ix_custody_events_actor_org", "custody_events", ["actor_organisation_id"]
    )

    # Append-only trigger: reject UPDATE and DELETE on custody_events.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fulfilment_reject_custody_event_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'custody_events is append-only: UPDATE and DELETE are not permitted';
        END;
        $$;
        """
    )
    op.execute(
        "CREATE TRIGGER custody_events_reject_update "
        "BEFORE UPDATE ON custody_events FOR EACH ROW "
        "EXECUTE FUNCTION fulfilment_reject_custody_event_mutation()"
    )
    op.execute(
        "CREATE TRIGGER custody_events_reject_delete "
        "BEFORE DELETE ON custody_events FOR EACH ROW "
        "EXECUTE FUNCTION fulfilment_reject_custody_event_mutation()"
    )

    # ------------------------------------------------------------------
    # disputes (created before buyer_receipts due to FK dependency)
    # ------------------------------------------------------------------
    op.create_table(
        "disputes",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "shipment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("shipments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "load_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("loads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "buyer_organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "transporter_organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "category",
            postgresql.ENUM(
                name="dispute_category",
                create_type=False,
                values_callable=lambda enum_class: DISPUTE_CATEGORY_VALUES,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(
                name="dispute_status",
                create_type=False,
                values_callable=lambda enum_class: DISPUTE_STATUS_VALUES,
            ),
            nullable=False,
            server_default=sa.text("'OPEN'::dispute_status"),
        ),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "supporting_evidence_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "responsible_parties",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column(
            "resolved_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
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
            "status IN ('OPEN','IN_REVIEW','RESOLVED','REJECTED','CLOSED')",
            name="ck_disputes_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_disputes_order_id", "disputes", ["order_id"])
    op.create_index("ix_disputes_shipment_id", "disputes", ["shipment_id"])
    op.create_index("ix_disputes_load_id", "disputes", ["load_id"])
    op.create_index(
        "ix_disputes_buyer_organisation_id", "disputes", ["buyer_organisation_id"]
    )
    op.create_index(
        "ix_disputes_transporter_organisation_id",
        "disputes",
        ["transporter_organisation_id"],
    )
    op.create_index("ix_disputes_status", "disputes", ["status"])

    # ------------------------------------------------------------------
    # buyer_receipts
    # ------------------------------------------------------------------
    op.create_table(
        "buyer_receipts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "shipment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("shipments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "load_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("loads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "buyer_organisation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organisations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "receipt_status",
            postgresql.ENUM(
                name="buyer_receipt_status",
                create_type=False,
                values_callable=lambda enum_class: RECEIPT_STATUS_VALUES,
            ),
            nullable=False,
        ),
        sa.Column("received_quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column("dispatch_weight", sa.Numeric(20, 4), nullable=False),
        sa.Column("weight_difference", sa.Numeric(20, 4), nullable=False),
        sa.Column(
            "tolerance_percent",
            sa.Numeric(6, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "within_tolerance",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column(
            "evidence_ids",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "dispute_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("disputes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "order_kept_open",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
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
            "received_quantity >= 0",
            name="ck_buyer_receipts_received_quantity_non_negative",
        ),
        sa.CheckConstraint(
            "dispatch_weight >= 0",
            name="ck_buyer_receipts_dispatch_weight_non_negative",
        ),
        sa.CheckConstraint(
            "tolerance_percent >= 0 AND tolerance_percent <= 100",
            name="ck_buyer_receipts_tolerance_range",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyer_receipts_shipment_id", "buyer_receipts", ["shipment_id"])
    op.create_index("ix_buyer_receipts_load_id", "buyer_receipts", ["load_id"])
    op.create_index(
        "ix_buyer_receipts_buyer_organisation_id",
        "buyer_receipts",
        ["buyer_organisation_id"],
    )
    op.create_index("ix_buyer_receipts_status", "buyer_receipts", ["receipt_status"])

    # ------------------------------------------------------------------
    # environmental_impacts
    # ------------------------------------------------------------------
    op.create_table(
        "environmental_impacts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "shipment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("shipments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "load_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("loads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("accepted_quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column(
            "estimated_diversion",
            sa.Numeric(20, 4),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("modelled_emissions_impact", sa.Numeric(20, 4), nullable=True),
        sa.Column("verified_emissions_reduction", sa.Numeric(20, 4), nullable=True),
        sa.Column("methodology_id", sa.String(128), nullable=True),
        sa.Column("methodology_version", sa.String(64), nullable=True),
        sa.Column(
            "methodology_validated",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("baseline_reference", sa.Text(), nullable=True),
        sa.Column(
            "unit", sa.String(32), nullable=False, server_default=sa.text("'kg CO2e'")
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
            "accepted_quantity >= 0",
            name="ck_environmental_impacts_accepted_quantity_non_negative",
        ),
        sa.CheckConstraint(
            "estimated_diversion >= 0",
            name="ck_environmental_impacts_estimated_diversion_non_negative",
        ),
        sa.CheckConstraint(
            "modelled_emissions_impact >= 0",
            name="ck_environmental_impacts_modelled_emissions_non_negative",
        ),
        sa.CheckConstraint(
            "verified_emissions_reduction IS NULL OR verified_emissions_reduction >= 0",
            name="ck_environmental_impacts_verified_reduction_non_negative",
        ),
        sa.CheckConstraint(
            "verified_emissions_reduction IS NULL OR "
            "(methodology_validated = true AND length(trim(baseline_reference)) > 0)",
            name="ck_environmental_impacts_reduction_requires_baseline",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_environmental_impacts_shipment_id", "environmental_impacts", ["shipment_id"]
    )
    op.create_index(
        "ix_environmental_impacts_load_id", "environmental_impacts", ["load_id"]
    )
    op.create_index(
        "ix_environmental_impacts_created_at", "environmental_impacts", ["created_at"]
    )

    # ------------------------------------------------------------------
    # Row-level security
    # ------------------------------------------------------------------
    _rls("custody_events", org_column="actor_organisation_id")
    # Buyer-scoped tables use the buyer organisation column for tenant scoping.
    _rls("buyer_receipts", org_column="buyer_organisation_id")
    _rls("disputes", org_column="buyer_organisation_id")


def downgrade() -> None:
    # Drop append-only triggers first.
    op.execute("DROP TRIGGER IF EXISTS custody_events_reject_delete ON custody_events")
    op.execute("DROP TRIGGER IF EXISTS custody_events_reject_update ON custody_events")
    op.execute("DROP FUNCTION IF EXISTS fulfilment_reject_custody_event_mutation()")

    # Drop RLS.
    _drop_rls("custody_events")
    _drop_rls("buyer_receipts")
    _drop_rls("disputes")
    for table in reversed(ORG_TABLES):
        _drop_rls(table)

    # Drop tables in reverse creation order.
    for table in reversed(CREATE_ORDER):
        op.drop_table(table)

    _drop_native_enums()
