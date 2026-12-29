"""Phase 3: Industrial exchange listing models.

Supply and demand listings for verified industrial organisations to publish
material supply and demand. The initial use case is fly ash from thermal power
plants to cement manufacturing in India, but the model is extensible to
additional industrial materials.

No CIRCUIT certification of materials is claimed or implied by these models.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.industrial_application import (
        IndustrialApplication,
        MaterialApplicationSuitability,
    )
    from app.models.material_concept import MaterialConcept
    from app.models.material_profile import MaterialProfile
    from app.models.organisation import Organisation
    from app.modules.knowledge_graph.models.facility import Facility


class ListingType(StrEnum):
    SUPPLY = "SUPPLY"
    DEMAND = "DEMAND"


class ListingStatus(StrEnum):
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    PUBLISHED = "PUBLISHED"
    PAUSED = "PAUSED"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"
    REJECTED = "REJECTED"


class PricingType(StrEnum):
    FIXED = "FIXED"
    NEGOTIABLE = "NEGOTIABLE"
    AUCTION = "AUCTION"
    POA = "POA"


class PriceBasis(StrEnum):
    """Interpretation of a supply listing's asking price (Phase 4)."""

    PER_TONNE = "PER_TONNE"
    TOTAL = "TOTAL"  # Price on application


class QuantityUnit(StrEnum):
    TONNE = "TONNE"
    KG = "KG"
    CUBIC_METER = "CUBIC_METER"
    LITRE = "LITRE"
    BAG = "BAG"
    OTHER = "OTHER"


class SupplyFrequency(StrEnum):
    ONE_OFF = "ONE_OFF"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    OTHER = "OTHER"


class PhysicalForm(StrEnum):
    POWDER = "POWDER"
    GRANULAR = "GRANULAR"
    SLURRY = "SLURRY"
    LIQUID = "LIQUID"
    BULK = "BULK"
    BAGGED = "BAGGED"
    OTHER = "OTHER"


# ---------------------------------------------------------------------------
# Allowed lifecycle transitions
# ---------------------------------------------------------------------------
# Key = current status, Value = set of statuses that may follow.
ALLOWED_LISTING_TRANSITIONS: dict[ListingStatus, set[ListingStatus]] = {
    ListingStatus.DRAFT: {
        ListingStatus.PENDING_REVIEW,
    },
    ListingStatus.PENDING_REVIEW: {
        ListingStatus.PUBLISHED,
        ListingStatus.REJECTED,
    },
    ListingStatus.PUBLISHED: {
        ListingStatus.PAUSED,
        ListingStatus.CLOSED,
        ListingStatus.EXPIRED,
    },
    ListingStatus.PAUSED: {
        ListingStatus.PUBLISHED,
        ListingStatus.CLOSED,
    },
    ListingStatus.CLOSED: set(),
    ListingStatus.EXPIRED: set(),
    ListingStatus.REJECTED: {
        ListingStatus.DRAFT,
    },
}

# Actions that trigger each transition, for audit clarity.
TRANSITION_ACTIONS: dict[tuple[ListingStatus, ListingStatus], str] = {
    (ListingStatus.DRAFT, ListingStatus.PENDING_REVIEW): "listing.submitted",
    (ListingStatus.PENDING_REVIEW, ListingStatus.PUBLISHED): "listing.published",
    (ListingStatus.PENDING_REVIEW, ListingStatus.REJECTED): "listing.rejected",
    (ListingStatus.PUBLISHED, ListingStatus.PAUSED): "listing.paused",
    (ListingStatus.PUBLISHED, ListingStatus.CLOSED): "listing.closed",
    (ListingStatus.PUBLISHED, ListingStatus.EXPIRED): "listing.expired",
    (ListingStatus.PAUSED, ListingStatus.PUBLISHED): "listing.resumed",
    (ListingStatus.PAUSED, ListingStatus.CLOSED): "listing.closed",
    (ListingStatus.REJECTED, ListingStatus.DRAFT): "listing.resubmitted",
}


def is_allowed_transition(from_status: ListingStatus, to_status: ListingStatus) -> bool:
    """Return True if the lifecycle transition from_status -> to_status is allowed."""
    return to_status in ALLOWED_LISTING_TRANSITIONS.get(from_status, set())


def transition_action(from_status: ListingStatus, to_status: ListingStatus) -> str:
    """Return the audit action name for a lifecycle transition."""
    return TRANSITION_ACTIONS.get((from_status, to_status), "listing.status_changed")


class SupplyListing(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A supply listing published by a verified organisation offering material.

    Fields capture the commercial and logistical details of material supply,
    including fly ash from thermal power plants to cement manufacturing.
    Quantities and money are stored as Numeric (decimal), never floating-point.
    """

    __tablename__ = "supply_listings"
    __table_args__ = (
        CheckConstraint(
            "available_quantity > 0",
            name="ck_supply_listings_available_quantity_positive",
        ),
        CheckConstraint(
            "minimum_order_quantity IS NULL OR minimum_order_quantity > 0",
            name="ck_supply_listings_min_order_quantity_positive",
        ),
        CheckConstraint(
            "minimum_order_quantity IS NULL OR minimum_order_quantity <= available_quantity",
            name="ck_supply_listings_min_order_lte_available",
        ),
        CheckConstraint(
            "asking_price IS NULL OR asking_price >= 0",
            name="ck_supply_listings_asking_price_non_negative",
        ),
        CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_supply_listings_currency_iso_3",
        ),
        CheckConstraint(
            "expiry_date IS NULL OR expiry_date >= availability_date",
            name="ck_supply_listings_expiry_after_availability",
        ),
        CheckConstraint(
            "price_basis IN ('PER_TONNE','TOTAL')",
            name="ck_supply_listings_price_basis",
        ),
        Index("ix_supply_listings_organisation_id", "organisation_id"),
        Index("ix_supply_listings_status", "status"),
        Index("ix_supply_listings_material_concept_id", "material_concept_id"),
        Index("ix_supply_listings_expiry_date", "expiry_date"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    facility_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    material_profile_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    material_concept_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_concepts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    suitability_assessment_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_application_suitability.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )
    available_quantity: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )
    quantity_unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="quantity_unit",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    minimum_order_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )
    supply_frequency: Mapped[str] = mapped_column(
        Enum(
            SupplyFrequency,
            name="supply_frequency",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    physical_form: Mapped[str] = mapped_column(
        Enum(
            PhysicalForm,
            name="physical_form",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    packaging: Mapped[str | None] = mapped_column(String(255), nullable=True)
    availability_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_recurring_availability: Mapped[bool] = mapped_column(
        nullable=False,
        server_default=text("false"),
        default=False,
    )
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    pricing_type: Mapped[str] = mapped_column(
        Enum(
            PricingType,
            name="pricing_type",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    asking_price: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 2),
        nullable=True,
    )
    price_basis: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'PER_TONNE'"),
        default="PER_TONNE",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        server_default=text("'INR'"),
        default="INR",
    )
    listing_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    supporting_evidence: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Evidence access grant IDs linked to this listing (restricted).",
    )
    status: Mapped[str] = mapped_column(
        Enum(
            ListingStatus,
            name="listing_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'DRAFT'::listing_status"),
        index=True,
        default=ListingStatus.DRAFT,
    )
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Module H: Fly ash allocation and regulatory references
    auction_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    allocation_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    allocation_authority: Mapped[str | None] = mapped_column(String(255), nullable=True)
    allocation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    allocation_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )
    allocation_outcome: Mapped[str | None] = mapped_column(String(255), nullable=True)
    allocation_documentation: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    # Lifecycle timestamps
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation] = relationship()
    facility: Mapped[Facility] = relationship()
    material_profile: Mapped[MaterialProfile] = relationship()
    material_concept: Mapped[MaterialConcept] = relationship()
    suitability_assessment: Mapped[MaterialApplicationSuitability | None] = (
        relationship()
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<SupplyListing {self.id} status={self.status} material={self.material_concept_id}>"

    @property
    def listing_status_enum(self) -> ListingStatus:
        return ListingStatus(self.status)

    @property
    def is_published(self) -> bool:
        return self.status == ListingStatus.PUBLISHED.value

    @property
    def is_expired(self) -> bool:
        if self.expiry_date is None:
            return False
        return self.expiry_date < date.today()


class DemandListing(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A demand listing published by a verified organisation seeking material.

    Captures the buyer's application, required material properties, quantity,
    delivery location and compliance conditions. Supports structured property
    requirements via JSONB.
    """

    __tablename__ = "demand_listings"
    __table_args__ = (
        CheckConstraint(
            "required_quantity > 0",
            name="ck_demand_listings_required_quantity_positive",
        ),
        CheckConstraint(
            "minimum_quantity IS NULL OR minimum_quantity > 0",
            name="ck_demand_listings_min_quantity_positive",
        ),
        CheckConstraint(
            "maximum_quantity IS NULL OR maximum_quantity > 0",
            name="ck_demand_listings_max_quantity_positive",
        ),
        CheckConstraint(
            "minimum_quantity IS NULL OR maximum_quantity IS NULL OR minimum_quantity <= maximum_quantity",
            name="ck_demand_listings_min_lte_max",
        ),
        CheckConstraint(
            "target_price IS NULL OR target_price >= 0",
            name="ck_demand_listings_target_price_non_negative",
        ),
        CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_demand_listings_currency_iso_3",
        ),
        Index("ix_demand_listings_organisation_id", "organisation_id"),
        Index("ix_demand_listings_status", "status"),
        Index("ix_demand_listings_material_concept_id", "material_concept_id"),
        Index("ix_demand_listings_expiry_date", "expiry_date"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    intended_application_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_applications.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    material_concept_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_concepts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    required_quantity: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
    )
    minimum_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )
    maximum_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )
    quantity_unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="quantity_unit_demand",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    required_material_properties: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured property requirements: list of {property_code, min_value, max_value, unit, is_mandatory}.",
    )
    delivery_location: Mapped[str] = mapped_column(String(255), nullable=False)
    delivery_location_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("delivery_locations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    target_delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    delivery_frequency: Mapped[str] = mapped_column(
        Enum(
            SupplyFrequency,
            name="supply_frequency_demand",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    target_price: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 2),
        nullable=True,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        server_default=text("'INR'"),
        default="INR",
    )
    required_permits_or_compliance: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="List of permit types or compliance conditions required from the supplier.",
    )
    supporting_specifications: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Supporting buyer specifications/document references.",
    )
    listing_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum(
            ListingStatus,
            name="demand_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'DRAFT'::demand_status"),
        index=True,
        default=ListingStatus.DRAFT,
    )
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Lifecycle timestamps
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organisation: Mapped[Organisation] = relationship()
    intended_application: Mapped[IndustrialApplication | None] = relationship()
    material_concept: Mapped[MaterialConcept] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<DemandListing {self.id} status={self.status} material={self.material_concept_id}>"

    @property
    def listing_status_enum(self) -> ListingStatus:
        return ListingStatus(self.status)

    @property
    def is_published(self) -> bool:
        return self.status == ListingStatus.PUBLISHED.value

    @property
    def is_expired(self) -> bool:
        if self.expiry_date is None:
            return False
        return self.expiry_date < date.today()


__all__ = [
    "ALLOWED_LISTING_TRANSITIONS",
    "DemandListing",
    "ListingStatus",
    "ListingType",
    "PhysicalForm",
    "PricingType",
    "QuantityUnit",
    "SupplyFrequency",
    "SupplyListing",
    "is_allowed_transition",
    "transition_action",
]
