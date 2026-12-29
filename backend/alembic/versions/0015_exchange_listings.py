"""Phase 3: Industrial exchange listings (supply and demand).

Revision ID: 0015_exchange_listings
Revises: 0014_phase2_governance
Create Date: 2026-12-27 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0015_exchange_listings"
down_revision: str | None = "0014_phase2_governance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LISTING_STATUS_VALUES = (
    "DRAFT",
    "PENDING_REVIEW",
    "PUBLISHED",
    "PAUSED",
    "CLOSED",
    "EXPIRED",
    "REJECTED",
)

PRICING_TYPE_VALUES = ("FIXED", "NEGOTIABLE", "AUCTION", "POA")

QUANTITY_UNIT_VALUES = ("TONNE", "KG", "CUBIC_METER", "LITRE", "BAG", "OTHER")

SUPPLY_FREQUENCY_VALUES = (
    "ONE_OFF",
    "DAILY",
    "WEEKLY",
    "MONTHLY",
    "QUARTERLY",
    "OTHER",
)

PHYSICAL_FORM_VALUES = (
    "POWDER",
    "GRANULAR",
    "SLURRY",
    "LIQUID",
    "BULK",
    "BAGGED",
    "OTHER",
)

DEMAND_STATUS_VALUES = (
    "DRAFT",
    "PENDING_REVIEW",
    "PUBLISHED",
    "PAUSED",
    "CLOSED",
    "EXPIRED",
    "REJECTED",
)


def _create_native_enums() -> None:
    listing_status = postgresql.ENUM(
        *LISTING_STATUS_VALUES, name="listing_status", create_type=False
    )
    pricing_type = postgresql.ENUM(
        *PRICING_TYPE_VALUES, name="pricing_type", create_type=False
    )
    quantity_unit = postgresql.ENUM(
        *QUANTITY_UNIT_VALUES, name="quantity_unit", create_type=False
    )
    quantity_unit_demand = postgresql.ENUM(
        *QUANTITY_UNIT_VALUES, name="quantity_unit_demand", create_type=False
    )
    supply_frequency = postgresql.ENUM(
        *SUPPLY_FREQUENCY_VALUES, name="supply_frequency", create_type=False
    )
    supply_frequency_demand = postgresql.ENUM(
        *SUPPLY_FREQUENCY_VALUES, name="supply_frequency_demand", create_type=False
    )
    physical_form = postgresql.ENUM(
        *PHYSICAL_FORM_VALUES, name="physical_form", create_type=False
    )
    demand_status = postgresql.ENUM(
        *DEMAND_STATUS_VALUES, name="demand_status", create_type=False
    )

    listing_status.create(op.get_bind(), checkfirst=False)
    pricing_type.create(op.get_bind(), checkfirst=False)
    quantity_unit.create(op.get_bind(), checkfirst=False)
    quantity_unit_demand.create(op.get_bind(), checkfirst=False)
    supply_frequency.create(op.get_bind(), checkfirst=False)
    supply_frequency_demand.create(op.get_bind(), checkfirst=False)
    physical_form.create(op.get_bind(), checkfirst=False)
    demand_status.create(op.get_bind(), checkfirst=False)


def _drop_native_enums() -> None:
    demand_status = postgresql.ENUM(name="demand_status", create_type=False)
    physical_form = postgresql.ENUM(name="physical_form", create_type=False)
    supply_frequency_demand = postgresql.ENUM(
        name="supply_frequency_demand", create_type=False
    )
    supply_frequency = postgresql.ENUM(name="supply_frequency", create_type=False)
    quantity_unit_demand = postgresql.ENUM(
        name="quantity_unit_demand", create_type=False
    )
    quantity_unit = postgresql.ENUM(name="quantity_unit", create_type=False)
    pricing_type = postgresql.ENUM(name="pricing_type", create_type=False)
    listing_status = postgresql.ENUM(name="listing_status", create_type=False)

    demand_status.drop(op.get_bind(), checkfirst=False)
    physical_form.drop(op.get_bind(), checkfirst=False)
    supply_frequency_demand.drop(op.get_bind(), checkfirst=False)
    supply_frequency.drop(op.get_bind(), checkfirst=False)
    quantity_unit_demand.drop(op.get_bind(), checkfirst=False)
    quantity_unit.drop(op.get_bind(), checkfirst=False)
    pricing_type.drop(op.get_bind(), checkfirst=False)
    listing_status.drop(op.get_bind(), checkfirst=False)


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


def upgrade() -> None:
    _create_native_enums()

    # --- supply_listings ---
    op.create_table(
        "supply_listings",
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
        ),
        sa.Column(
            "facility_id",
            postgresql.UUID(as_uuid=True),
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
            "suitability_assessment_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "available_quantity",
            sa.Numeric(20, 4),
            nullable=False,
        ),
        sa.Column(
            "quantity_unit",
            postgresql.ENUM(name="quantity_unit", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "minimum_order_quantity",
            sa.Numeric(20, 4),
            nullable=True,
        ),
        sa.Column(
            "supply_frequency",
            postgresql.ENUM(name="supply_frequency", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "physical_form",
            postgresql.ENUM(name="physical_form", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "packaging",
            sa.String(255),
            nullable=True,
        ),
        sa.Column(
            "availability_date",
            sa.Date,
            nullable=False,
        ),
        sa.Column(
            "expected_recurring_availability",
            sa.Boolean,
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "location",
            sa.String(255),
            nullable=False,
        ),
        sa.Column(
            "pricing_type",
            postgresql.ENUM(name="pricing_type", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "asking_price",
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
            "listing_description",
            sa.Text,
            nullable=True,
        ),
        sa.Column(
            "supporting_evidence",
            postgresql.JSONB,
            nullable=True,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="listing_status", create_type=False),
            nullable=False,
            server_default=sa.text("'DRAFT'::listing_status"),
        ),
        sa.Column(
            "expiry_date",
            sa.Date,
            nullable=True,
        ),
        sa.Column(
            "auction_reference",
            sa.String(255),
            nullable=True,
        ),
        sa.Column(
            "allocation_reference",
            sa.String(255),
            nullable=True,
        ),
        sa.Column(
            "allocation_authority",
            sa.String(255),
            nullable=True,
        ),
        sa.Column(
            "allocation_date",
            sa.Date,
            nullable=True,
        ),
        sa.Column(
            "allocation_quantity",
            sa.Numeric(20, 4),
            nullable=True,
        ),
        sa.Column(
            "allocation_outcome",
            sa.String(255),
            nullable=True,
        ),
        sa.Column(
            "allocation_documentation",
            postgresql.JSONB,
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
            "published_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "paused_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "closed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "rejection_reason",
            sa.Text,
            nullable=True,
        ),
        sa.CheckConstraint(
            "available_quantity > 0",
            name="ck_supply_listings_available_quantity_positive",
        ),
        sa.CheckConstraint(
            "minimum_order_quantity IS NULL OR minimum_order_quantity > 0",
            name="ck_supply_listings_min_order_quantity_positive",
        ),
        sa.CheckConstraint(
            "minimum_order_quantity IS NULL OR minimum_order_quantity <= available_quantity",
            name="ck_supply_listings_min_order_lte_available",
        ),
        sa.CheckConstraint(
            "asking_price IS NULL OR asking_price >= 0",
            name="ck_supply_listings_asking_price_non_negative",
        ),
        sa.CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_supply_listings_currency_iso_3",
        ),
        sa.CheckConstraint(
            "expiry_date IS NULL OR expiry_date >= availability_date",
            name="ck_supply_listings_expiry_after_availability",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_supply_listings_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["facility_id"],
            ["facilities.id"],
            name="fk_supply_listings_facility_id_facilities",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["material_profile_id"],
            ["material_profiles.id"],
            name="fk_supply_listings_material_profile_id_material_profiles",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_supply_listings_material_concept_id_material_concepts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["suitability_assessment_id"],
            ["material_application_suitability.id"],
            name="fk_supply_listing_suitability_assessment",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_supply_listings"),
    )

    op.create_index(
        "ix_supply_listings_organisation_id",
        "supply_listings",
        ["organisation_id"],
    )
    op.create_index(
        "ix_supply_listings_facility_id",
        "supply_listings",
        ["facility_id"],
    )
    op.create_index(
        "ix_supply_listings_material_profile_id",
        "supply_listings",
        ["material_profile_id"],
    )
    op.create_index(
        "ix_supply_listings_material_concept_id",
        "supply_listings",
        ["material_concept_id"],
    )
    op.create_index(
        "ix_supply_listings_suitability_assessment_id",
        "supply_listings",
        ["suitability_assessment_id"],
    )
    op.create_index("ix_supply_listings_status", "supply_listings", ["status"])
    op.create_index(
        "ix_supply_listings_expiry_date", "supply_listings", ["expiry_date"]
    )

    _rls("supply_listings")

    # --- demand_listings ---
    op.create_table(
        "demand_listings",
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
        ),
        sa.Column(
            "intended_application_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "material_concept_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "required_quantity",
            sa.Numeric(20, 4),
            nullable=False,
        ),
        sa.Column(
            "minimum_quantity",
            sa.Numeric(20, 4),
            nullable=True,
        ),
        sa.Column(
            "maximum_quantity",
            sa.Numeric(20, 4),
            nullable=True,
        ),
        sa.Column(
            "quantity_unit",
            postgresql.ENUM(name="quantity_unit_demand", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "required_material_properties",
            postgresql.JSONB,
            nullable=True,
        ),
        sa.Column(
            "delivery_location",
            sa.String(255),
            nullable=False,
        ),
        sa.Column(
            "target_delivery_date",
            sa.Date,
            nullable=False,
        ),
        sa.Column(
            "delivery_frequency",
            postgresql.ENUM(name="supply_frequency_demand", create_type=False),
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
            "required_permits_or_compliance",
            postgresql.JSONB,
            nullable=True,
        ),
        sa.Column(
            "supporting_specifications",
            postgresql.JSONB,
            nullable=True,
        ),
        sa.Column(
            "listing_description",
            sa.Text,
            nullable=True,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="demand_status", create_type=False),
            nullable=False,
            server_default=sa.text("'DRAFT'::demand_status"),
        ),
        sa.Column(
            "expiry_date",
            sa.Date,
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
            "published_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "paused_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "closed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "rejection_reason",
            sa.Text,
            nullable=True,
        ),
        sa.CheckConstraint(
            "required_quantity > 0",
            name="ck_demand_listings_required_quantity_positive",
        ),
        sa.CheckConstraint(
            "minimum_quantity IS NULL OR minimum_quantity > 0",
            name="ck_demand_listings_min_quantity_positive",
        ),
        sa.CheckConstraint(
            "maximum_quantity IS NULL OR maximum_quantity > 0",
            name="ck_demand_listings_max_quantity_positive",
        ),
        sa.CheckConstraint(
            "minimum_quantity IS NULL OR maximum_quantity IS NULL OR minimum_quantity <= maximum_quantity",
            name="ck_demand_listings_min_lte_max",
        ),
        sa.CheckConstraint(
            "target_price IS NULL OR target_price >= 0",
            name="ck_demand_listings_target_price_non_negative",
        ),
        sa.CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_demand_listings_currency_iso_3",
        ),
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_demand_listings_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["intended_application_id"],
            ["industrial_applications.id"],
            name="fk_demand_listing_intended_application",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_concept_id"],
            ["material_concepts.id"],
            name="fk_demand_listings_material_concept_id_material_concepts",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_demand_listings"),
    )

    op.create_index(
        "ix_demand_listings_organisation_id",
        "demand_listings",
        ["organisation_id"],
    )
    op.create_index(
        "ix_demand_listings_intended_application_id",
        "demand_listings",
        ["intended_application_id"],
    )
    op.create_index(
        "ix_demand_listings_material_concept_id",
        "demand_listings",
        ["material_concept_id"],
    )
    op.create_index("ix_demand_listings_status", "demand_listings", ["status"])
    op.create_index(
        "ix_demand_listings_expiry_date", "demand_listings", ["expiry_date"]
    )

    _rls("demand_listings")

    # --- listing_audit_events ---
    op.create_table(
        "listing_audit_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "listing_type",
            sa.String(16),
            nullable=False,
        ),
        sa.Column(
            "listing_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "organisation_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "action",
            sa.String(100),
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
            nullable=True,
        ),
        sa.Column(
            "event_metadata",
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
        sa.ForeignKeyConstraint(
            ["organisation_id"],
            ["organisations.id"],
            name="fk_listing_audit_events_organisation_id_organisations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_listing_audit_events_actor_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_listing_audit_events"),
    )

    op.create_index(
        "ix_listing_audit_events_listing",
        "listing_audit_events",
        ["listing_type", "listing_id"],
    )
    op.create_index(
        "ix_listing_audit_events_org_created",
        "listing_audit_events",
        ["organisation_id", "created_at"],
    )

    _rls("listing_audit_events")


def downgrade() -> None:
    op.drop_table("listing_audit_events")
    op.drop_table("demand_listings")
    op.drop_table("supply_listings")

    _drop_native_enums()
