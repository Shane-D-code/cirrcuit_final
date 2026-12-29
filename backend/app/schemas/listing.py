"""Phase 3: Industrial exchange listing schemas.

Public and restricted listing variants implement Module F privacy:
public fields may be returned to any authenticated caller; restricted
fields (exact facility address, confidential reports, contact information,
commercially sensitive data) are only returned to the listing's owning
organisation or through an explicit access grant.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.listing import (
    ListingStatus,
    PhysicalForm,
    PriceBasis,
    PricingType,
    QuantityUnit,
    SupplyFrequency,
)

# ---------------------------------------------------------------------------
# Shared field types
# ---------------------------------------------------------------------------

PositiveQuantity = Annotated[
    Decimal,
    Field(
        gt=0,
        max_digits=20,
        decimal_places=4,
        description="Quantity as a decimal value.",
    ),
]

MoneyAmount = Annotated[
    Decimal | None,
    Field(
        ge=0,
        max_digits=20,
        decimal_places=2,
        description="Monetary amount as a decimal value.",
    ),
]

CurrencyCode = Annotated[
    str,
    Field(
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
        description="ISO 4217 currency code (e.g. INR, USD).",
    ),
]

# ---------------------------------------------------------------------------
# Supply listing - public (safe for cross-organisation viewing)
# ---------------------------------------------------------------------------


class SupplyListingPublic(BaseModel):
    """Publicly visible supply listing fields. No restricted data."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    material_concept_id: UUID
    material_profile_id: UUID
    available_quantity: Decimal
    quantity_unit: QuantityUnit
    minimum_order_quantity: Decimal | None
    supply_frequency: SupplyFrequency
    physical_form: PhysicalForm
    packaging: str | None
    availability_date: date
    expected_recurring_availability: bool
    location: str  # Generalised location only
    pricing_type: PricingType
    asking_price: Decimal | None
    price_basis: PriceBasis
    currency: str
    listing_description: str | None
    status: ListingStatus
    expiry_date: date | None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Supply listing - restricted (owning organisation only)
# ---------------------------------------------------------------------------


class SupplyListingRestricted(SupplyListingPublic):
    """Restricted supply listing fields, only visible to the owning organisation."""

    organisation_id: UUID
    facility_id: UUID  # Exact facility identity
    suitability_assessment_id: UUID | None
    supporting_evidence: dict | None  # Evidence access grant references
    published_at: datetime | None
    paused_at: datetime | None
    closed_at: datetime | None
    rejected_at: datetime | None
    rejection_reason: str | None
    # Module H: allocation / auction references (commercially sensitive)
    auction_reference: str | None
    allocation_reference: str | None
    allocation_authority: str | None
    allocation_date: date | None
    allocation_quantity: Decimal | None
    allocation_outcome: str | None
    allocation_documentation: dict | None


# ---------------------------------------------------------------------------
# Supply listing create / update
# ---------------------------------------------------------------------------


class SupplyListingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    facility_id: UUID
    material_profile_id: UUID
    material_concept_id: UUID
    suitability_assessment_id: UUID | None = None
    available_quantity: PositiveQuantity
    quantity_unit: QuantityUnit
    minimum_order_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    supply_frequency: SupplyFrequency
    physical_form: PhysicalForm
    packaging: str | None = Field(default=None, max_length=255)
    availability_date: date
    expected_recurring_availability: bool = False
    location: str = Field(min_length=1, max_length=255)
    pricing_type: PricingType = PricingType.POA
    asking_price: MoneyAmount = None
    price_basis: PriceBasis = PriceBasis.PER_TONNE
    currency: CurrencyCode = "INR"
    listing_description: str | None = Field(default=None, max_length=4000)
    supporting_evidence: list[UUID] | None = None
    expiry_date: date | None = None
    # Module H: allocation / auction references
    auction_reference: str | None = Field(default=None, max_length=255)
    allocation_reference: str | None = Field(default=None, max_length=255)
    allocation_authority: str | None = Field(default=None, max_length=255)
    allocation_date: date | None = None
    allocation_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    allocation_outcome: str | None = Field(default=None, max_length=255)
    allocation_documentation: dict | None = None

    @field_validator("minimum_order_quantity")
    @classmethod
    def _min_order_lte_available(cls, v: Decimal | None, info: Any) -> Decimal | None:
        if v is not None:
            avail = info.data.get("available_quantity")
            if avail is not None and v > avail:
                raise ValueError(
                    "minimum_order_quantity cannot exceed available_quantity"
                )
        return v

    @field_validator("expiry_date")
    @classmethod
    def _expiry_after_availability(cls, v: date | None, info: Any) -> date | None:
        if v is not None:
            avail = info.data.get("availability_date")
            if avail is not None and v < avail:
                raise ValueError("expiry_date must be on or after availability_date")
        return v


class SupplyListingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    facility_id: UUID | None = None
    material_profile_id: UUID | None = None
    material_concept_id: UUID | None = None
    suitability_assessment_id: UUID | None = None
    available_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    quantity_unit: QuantityUnit | None = None
    minimum_order_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    supply_frequency: SupplyFrequency | None = None
    physical_form: PhysicalForm | None = None
    packaging: str | None = Field(default=None, max_length=255)
    availability_date: date | None = None
    expected_recurring_availability: bool | None = None
    location: str | None = Field(default=None, min_length=1, max_length=255)
    pricing_type: PricingType | None = None
    asking_price: MoneyAmount = None
    price_basis: PriceBasis | None = None
    currency: CurrencyCode | None = None
    listing_description: str | None = Field(default=None, max_length=4000)
    supporting_evidence: list[UUID] | None = None
    expiry_date: date | None = None
    auction_reference: str | None = Field(default=None, max_length=255)
    allocation_reference: str | None = Field(default=None, max_length=255)
    allocation_authority: str | None = Field(default=None, max_length=255)
    allocation_date: date | None = None
    allocation_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    allocation_outcome: str | None = Field(default=None, max_length=255)
    allocation_documentation: dict | None = None


# ---------------------------------------------------------------------------
# Supply listing actions
# ---------------------------------------------------------------------------


class SupplyListingSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Submission moves DRAFT -> PENDING_REVIEW. No body fields required.


class SupplyListingPublish(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Publication moves PENDING_REVIEW -> PUBLISHED (reviewer action).


class SupplyListingPause(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=1000)


class SupplyListingResume(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SupplyListingClose(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=1000)


class SupplyListingReject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rejection_reason: str = Field(min_length=1, max_length=2000)


class SupplyListingResubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Rejected -> DRAFT to allow corrections and re-submission.


# ---------------------------------------------------------------------------
# Demand listing - public
# ---------------------------------------------------------------------------


class DemandListingPublic(BaseModel):
    """Publicly visible demand listing fields. No restricted data."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    material_concept_id: UUID
    required_quantity: Decimal
    minimum_quantity: Decimal | None
    maximum_quantity: Decimal | None
    quantity_unit: QuantityUnit
    required_material_properties: list[dict] | None
    delivery_location: str  # Generalised delivery location
    target_delivery_date: date
    delivery_frequency: SupplyFrequency
    target_price: Decimal | None
    currency: str
    listing_description: str | None
    status: ListingStatus
    expiry_date: date | None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Demand listing - restricted
# ---------------------------------------------------------------------------


class DemandListingRestricted(DemandListingPublic):
    """Restricted demand listing fields, only visible to the buying organisation."""

    organisation_id: UUID
    intended_application_id: UUID | None
    delivery_location_id: UUID | None
    required_permits_or_compliance: list[str] | None
    supporting_specifications: dict | None
    published_at: datetime | None
    paused_at: datetime | None
    closed_at: datetime | None
    rejected_at: datetime | None
    rejection_reason: str | None


# ---------------------------------------------------------------------------
# Demand listing create / update
# ---------------------------------------------------------------------------


class DemandListingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intended_application_id: UUID | None = None
    material_concept_id: UUID
    required_quantity: PositiveQuantity
    minimum_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    maximum_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    quantity_unit: QuantityUnit
    required_material_properties: list[dict] | None = None
    delivery_location: str = Field(min_length=1, max_length=255)
    delivery_location_id: UUID | None = None
    target_delivery_date: date
    delivery_frequency: SupplyFrequency = SupplyFrequency.ONE_OFF
    target_price: MoneyAmount = None
    currency: CurrencyCode = "INR"
    required_permits_or_compliance: list[str] | None = None
    supporting_specifications: dict | None = None
    listing_description: str | None = Field(default=None, max_length=4000)
    expiry_date: date | None = None

    @field_validator("minimum_quantity")
    @classmethod
    def _min_lte_max(cls, v: Decimal | None, info: Any) -> Decimal | None:
        if v is not None:
            max_q = info.data.get("maximum_quantity")
            if max_q is not None and v > max_q:
                raise ValueError("minimum_quantity cannot exceed maximum_quantity")
        return v


class DemandListingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intended_application_id: UUID | None = None
    material_concept_id: UUID | None = None
    required_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    minimum_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    maximum_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    quantity_unit: QuantityUnit | None = None
    required_material_properties: list[dict] | None = None
    delivery_location: str | None = Field(default=None, min_length=1, max_length=255)
    delivery_location_id: UUID | None = None
    target_delivery_date: date | None = None
    delivery_frequency: SupplyFrequency | None = None
    target_price: MoneyAmount = None
    currency: CurrencyCode | None = None
    required_permits_or_compliance: list[str] | None = None
    supporting_specifications: dict | None = None
    listing_description: str | None = Field(default=None, max_length=4000)
    expiry_date: date | None = None


# ---------------------------------------------------------------------------
# Demand listing actions
# ---------------------------------------------------------------------------


class DemandListingSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DemandListingPublish(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DemandListingPause(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=1000)


class DemandListingResume(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DemandListingClose(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=1000)


class DemandListingReject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rejection_reason: str = Field(min_length=1, max_length=2000)


class DemandListingResubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Listing list / filter params
# ---------------------------------------------------------------------------


class ListingListParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_concept_id: UUID | None = None
    location: str | None = None
    status: ListingStatus | None = None
    availability_date_from: date | None = None
    availability_date_to: date | None = None
    organisation_type: str | None = None
    min_quantity: Decimal | None = Field(default=None, gt=0)
    max_quantity: Decimal | None = Field(default=None, gt=0)
    quantity_unit: QuantityUnit | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class ListingListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[Any]
    total: int
    page: int
    page_size: int
    pages: int
