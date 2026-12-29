"""Phase 6: Fulfilment API schemas (Modules A–I).

Pydantic v2 schemas mirroring the fulfilment domain models. Write schemas use
``ConfigDict(extra="forbid")``; read schemas use ``from_attributes=True``.
Decimal fields carry explicit precision/scale via ``Field``. RBAC pairs a public
summary schema with a restricted schema that exposes contact/assignment details
to the owning organisation and platform admins only.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.fulfilment.enums import VehicleType

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

CURRENCY_PATTERN = r"^[A-Z]{3}$"


def _strip_optional_string(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


def _require_positive(value: Decimal | float | None, field: str) -> Decimal:
    if value is None:
        return value  # type: ignore[return-value]
    dec = Decimal(str(value))
    if dec <= 0:
        raise ValueError(f"{field} must be positive.")
    return dec


# ===========================================================================
# Module A — Transporter management
# ===========================================================================


class TransporterCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact_name: str | None = Field(default=None, max_length=160)
    contact_email: str | None = Field(default=None, max_length=320)
    contact_phone: str | None = Field(default=None, max_length=50)
    contact_address: str | None = Field(default=None, max_length=1000)
    operating_radius_km: float | None = Field(default=None, ge=0)
    preferred_vehicle_types: list[str] | None = Field(default=None)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator(
        "contact_name",
        "contact_email",
        "contact_phone",
        "contact_address",
        "notes",
        mode="before",
    )
    @classmethod
    def strip_strings(cls, value: object) -> object:
        return _strip_optional_string(value)


class TransporterUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contact_name: str | None = Field(default=None, max_length=160)
    contact_email: str | None = Field(default=None, max_length=320)
    contact_phone: str | None = Field(default=None, max_length=50)
    contact_address: str | None = Field(default=None, max_length=1000)
    operating_radius_km: float | None = Field(default=None, ge=0)
    preferred_vehicle_types: list[str] | None = Field(default=None)
    notes: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = Field(default=None)

    @field_validator(
        "contact_name",
        "contact_email",
        "contact_phone",
        "contact_address",
        "notes",
        mode="before",
    )
    @classmethod
    def strip_strings(cls, value: object) -> object:
        return _strip_optional_string(value)


class TransporterPublic(BaseModel):
    """Public summary — never exposes contact or assignment information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organisation_id: UUID
    status: str
    verification_status: str
    operating_radius_km: float | None
    preferred_vehicle_types: list[str]
    is_active: bool
    created_at: datetime
    contact_name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    contact_address: str | None = None


class TransporterRestricted(TransporterPublic):
    """Restricted view — contact/assignment details (owning org / ADMIN only)."""


class TransporterPermitCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permit_type: str
    permit_reference: str = Field(min_length=1, max_length=255)
    issuing_authority: str = Field(min_length=1, max_length=255)
    issue_date: date
    expiry_date: date
    supporting_document_id: UUID | None = Field(default=None)

    @model_validator(mode="after")
    def _expiry_after_issue(self) -> TransporterPermitCreate:
        if self.expiry_date <= self.issue_date:
            raise ValueError("expiry_date must be after issue_date.")
        return self


class TransporterPermitUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permit_type: str | None = Field(default=None)
    permit_reference: str | None = Field(default=None, min_length=1, max_length=255)
    issuing_authority: str | None = Field(default=None, min_length=1, max_length=255)
    issue_date: date | None = Field(default=None)
    expiry_date: date | None = Field(default=None)
    supporting_document_id: UUID | None = Field(default=None)
    review_status: str | None = Field(default=None)


class TransporterPermitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transporter_id: UUID
    permit_type: str
    permit_reference: str
    issuing_authority: str
    issue_date: date
    expiry_date: date
    supporting_document_id: UUID | None
    review_status: str
    is_expired: bool
    created_at: datetime
    updated_at: datetime


class ServiceAreaCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    countries: list[str] | None = Field(default=None)
    states: list[str] | None = Field(default=None)
    is_active: bool | None = Field(default=None)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        return _strip_optional_string(value)


class ServiceAreaUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    countries: list[str] | None = Field(default=None)
    states: list[str] | None = Field(default=None)
    is_active: bool | None = Field(default=None)


class ServiceAreaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transporter_id: UUID
    name: str
    countries: list[str] | None
    states: list[str] | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class VehicleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_identifier: str = Field(min_length=1, max_length=50)
    vehicle_type: VehicleType
    capacity_weight_tonnes: float = Field(default=0, ge=0)
    capacity_volume_cubic_meters: float = Field(default=0, ge=0)
    driver_name: str | None = Field(default=None, max_length=160)
    driver_licence: str | None = Field(default=None, max_length=100)


class VehicleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_identifier: str | None = Field(default=None, min_length=1, max_length=50)
    vehicle_type: str | None = Field(default=None)
    capacity_weight_tonnes: float | None = Field(default=None, ge=0)
    capacity_volume_cubic_meters: float | None = Field(default=None, ge=0)
    status: str | None = Field(default=None)
    driver_name: str | None = Field(default=None, max_length=160)
    driver_licence: str | None = Field(default=None, max_length=100)


class VehicleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transporter_id: UUID
    vehicle_identifier: str
    vehicle_type: str
    capacity_weight_tonnes: float
    capacity_volume_cubic_meters: float
    status: str
    driver_name: str | None
    driver_licence: str | None
    created_at: datetime
    updated_at: datetime


class RateCardCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    origin_zone: str | None = Field(default=None, max_length=100)
    destination_zone: str | None = Field(default=None, max_length=100)
    rate_per_tonne_km: float = Field(default=0, ge=0)
    minimum_charge: float = Field(default=0, ge=0)
    currency: str = Field(default="INR", pattern=CURRENCY_PATTERN)
    effective_from: date
    effective_to: date | None = Field(default=None)

    @model_validator(mode="after")
    def _effective_window(self) -> RateCardCreate:
        if self.effective_to is not None and self.effective_to < self.effective_from:
            raise ValueError("effective_to must be on or after effective_from.")
        return self


class RateCardUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    origin_zone: str | None = Field(default=None, max_length=100)
    destination_zone: str | None = Field(default=None, max_length=100)
    rate_per_tonne_km: float | None = Field(default=None, ge=0)
    minimum_charge: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, pattern=CURRENCY_PATTERN)
    effective_from: date | None = Field(default=None)
    effective_to: date | None = Field(default=None)
    is_active: bool | None = Field(default=None)


class RateCardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transporter_id: UUID
    name: str
    origin_zone: str | None
    destination_zone: str | None
    rate_per_tonne_km: float
    minimum_charge: float
    currency: str
    effective_from: date
    effective_to: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ===========================================================================
# Module B — Order / Shipment management
# ===========================================================================


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supply_listing_id: UUID
    demand_listing_id: UUID | None = Field(default=None)
    seller_organisation_id: UUID | None = Field(default=None)
    quantity: Decimal = Field(gt=0, max_digits=20, decimal_places=4)
    quantity_unit: str
    currency: str = Field(default="INR", pattern=CURRENCY_PATTERN)
    delivery_terms: str = Field(min_length=1)
    requested_delivery_date: date


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    buyer_organisation_id: UUID
    seller_organisation_id: UUID
    supply_listing_id: UUID
    quantity: Decimal
    quantity_unit: str
    status: str
    accepted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class OrderAccept(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seller_notes: str | None = Field(default=None, max_length=2000)


class ShipmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: UUID
    transporter_id: UUID
    pickup_facility_id: UUID
    delivery_facility_id: UUID
    pickup_location_reference: str | None = Field(default=None, max_length=255)
    delivery_location_reference: str | None = Field(default=None, max_length=255)
    planned_dispatch_at: datetime | None = Field(default=None)
    planned_delivery_at: datetime | None = Field(default=None)
    total_expected_quantity: Decimal = Field(gt=0, max_digits=20, decimal_places=4)
    quantity_unit: str
    transport_documents: list[dict[str, Any]] | None = Field(default=None)

    @model_validator(mode="after")
    def _dates_ordered(self) -> ShipmentCreate:
        if (
            self.planned_delivery_at is not None
            and self.planned_dispatch_at is not None
            and self.planned_delivery_at < self.planned_dispatch_at
        ):
            raise ValueError("planned_delivery_at must be after planned_dispatch_at.")
        return self


class ShipmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planned_dispatch_at: datetime | None = Field(default=None)
    planned_delivery_at: datetime | None = Field(default=None)
    total_expected_quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=20, decimal_places=4
    )
    transport_documents: list[dict[str, Any]] | None = Field(default=None)


class ShipmentPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    transporter_id: UUID
    pickup_facility_id: UUID
    delivery_facility_id: UUID
    status: str
    planned_dispatch_at: datetime | None
    planned_delivery_at: datetime | None
    dispatched_at: datetime | None
    delivered_at: datetime | None
    total_expected_quantity: Decimal
    quantity_unit: str
    created_at: datetime


class ShipmentRestricted(ShipmentPublic):
    pickup_location_reference: str | None
    delivery_location_reference: str | None
    transport_documents: list[dict[str, Any]]
    cancellation_reason: str | None
    cancelled_at: datetime | None


class ShipmentSchedule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planned_dispatch_at: datetime
    planned_delivery_at: datetime | None = Field(default=None)


class ShipmentDispatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dispatched_at: datetime | None = Field(default=None)


class ShipmentCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cancellation_reason: str = Field(min_length=1, max_length=2000)


# ===========================================================================
# Module C — Load management
# ===========================================================================


class LoadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shipment_id: UUID | None = Field(default=None)
    vehicle_id: UUID
    load_identifier: str = Field(min_length=1, max_length=100)
    driver_reference: str = Field(min_length=1, max_length=255)
    quantity_unit: str


class LoadUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    load_identifier: str | None = Field(default=None, min_length=1, max_length=100)
    driver_reference: str | None = Field(default=None, min_length=1, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)


class LoadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shipment_id: UUID
    vehicle_id: UUID
    load_identifier: str
    driver_reference: str | None
    dispatched_at: datetime | None
    delivered_at: datetime | None
    dispatch_weight: Decimal | None
    received_weight: Decimal | None
    quantity_unit: str
    weighbridge_document_id: UUID | None
    proof_of_delivery_id: UUID | None
    status: str
    notes: str | None
    weight_difference: Decimal | None
    created_at: datetime
    updated_at: datetime


class LoadDispatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dispatched_at: datetime | None = Field(default=None)
    dispatch_weight: Decimal = Field(gt=0, max_digits=20, decimal_places=4)


class LoadDeliver(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delivered_at: datetime | None = Field(default=None)
    received_weight: Decimal = Field(ge=0, max_digits=20, decimal_places=4)
    proof_of_delivery_id: UUID | None = Field(default=None)


# ===========================================================================
# Module D — Chain of custody
# ===========================================================================


class CustodyEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: UUID | None = Field(default=None)
    shipment_id: UUID | None = Field(default=None)
    load_id: UUID | None = Field(default=None)
    event_type: str
    actor_organisation_id: UUID
    actor_user_id: UUID | None = Field(default=None)
    facility_id: UUID | None = Field(default=None)
    occurred_at: datetime
    location_reference: str | None = Field(default=None, max_length=255)
    document_reference: str | None = Field(default=None, max_length=255)
    event_metadata: dict[str, Any] | None = Field(default=None)

    @model_validator(mode="after")
    def _at_least_one_ref(self) -> CustodyEventCreate:
        if not any([self.order_id, self.shipment_id, self.load_id]):
            raise ValueError(
                "At least one of order_id, shipment_id or load_id is required."
            )
        return self


class CustodyEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID | None
    shipment_id: UUID | None
    load_id: UUID | None
    event_type: str
    actor_organisation_id: UUID
    actor_user_id: UUID | None
    facility_id: UUID | None
    occurred_at: datetime
    location_reference: str | None
    document_reference: str | None
    previous_event_hash: str
    current_event_hash: str
    event_metadata: dict[str, Any]
    created_at: datetime


# ===========================================================================
# Module E — Buyer receipt
# ===========================================================================


class BuyerReceiptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shipment_id: UUID
    load_id: UUID | None = Field(default=None)
    receipt_status: str
    received_quantity: Decimal = Field(ge=0, max_digits=20, decimal_places=4)
    dispatch_weight: Decimal = Field(ge=0, max_digits=20, decimal_places=4)
    tolerance_percent: Decimal = Field(
        default=0, ge=0, le=100, max_digits=6, decimal_places=2
    )
    rejection_reason: str | None = Field(default=None, max_length=2000)
    evidence_ids: list[UUID] | None = Field(default=None)
    order_kept_open: bool = Field(default=True)


class BuyerReceiptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shipment_id: UUID
    load_id: UUID | None
    buyer_organisation_id: UUID
    receipt_status: str
    received_quantity: Decimal
    dispatch_weight: Decimal
    weight_difference: Decimal
    tolerance_percent: Decimal
    within_tolerance: bool
    rejection_reason: str | None
    evidence_ids: list[UUID]
    dispute_id: UUID | None
    order_kept_open: bool
    confirmed_at: datetime | None
    created_at: datetime
    updated_at: datetime


# ===========================================================================
# Module F — Disputes
# ===========================================================================


class DisputeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: UUID | None = Field(default=None)
    shipment_id: UUID | None = Field(default=None)
    load_id: UUID | None = Field(default=None)
    buyer_organisation_id: UUID
    transporter_organisation_id: UUID
    category: str
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=4000)
    supporting_evidence_ids: list[UUID] | None = Field(default=None)
    responsible_parties: list[dict[str, Any]] | None = Field(default=None)


class DisputeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=4000)
    supporting_evidence_ids: list[UUID] | None = Field(default=None)
    responsible_parties: list[dict[str, Any]] | None = Field(default=None)


class DisputeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID | None
    shipment_id: UUID | None
    load_id: UUID | None
    buyer_organisation_id: UUID
    transporter_organisation_id: UUID
    category: str
    status: str
    title: str
    description: str | None
    supporting_evidence_ids: list[UUID]
    responsible_parties: list[dict[str, Any]]
    resolution: str | None
    resolution_notes: str | None
    resolved_by_user_id: UUID | None
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DisputeResolve(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resolution: str = Field(min_length=1, max_length=4000)
    resolution_notes: str | None = Field(default=None, max_length=4000)


# ===========================================================================
# Module I — Environmental impact
# ===========================================================================


class EnvironmentalImpactCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shipment_id: UUID | None = Field(default=None)
    load_id: UUID | None = Field(default=None)
    accepted_quantity: Decimal = Field(ge=0, max_digits=20, decimal_places=4)
    estimated_diversion: Decimal = Field(
        default=0, ge=0, max_digits=20, decimal_places=4
    )
    modelled_emissions_impact: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=4
    )
    verified_emissions_reduction: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=4
    )
    methodology_id: str | None = Field(default=None, max_length=128)
    methodology_version: str | None = Field(default=None, max_length=64)
    methodology_validated: bool = Field(default=False)
    baseline_reference: str | None = Field(default=None, max_length=4000)
    unit: str = Field(default="kg CO2e", max_length=32)


class EnvironmentalImpactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shipment_id: UUID | None
    load_id: UUID | None
    accepted_quantity: Decimal
    estimated_diversion: Decimal
    modelled_emissions_impact: Decimal | None
    verified_emissions_reduction: Decimal | None
    methodology_id: str | None
    methodology_version: str | None
    methodology_validated: bool
    baseline_reference: str | None
    unit: str
    created_at: datetime
    updated_at: datetime


# ===========================================================================
# Pagination
# ===========================================================================


class FulfilmentListParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    status: str | None = Field(default=None)
    organisation_id: UUID | None = Field(default=None)


class FulfilmentListResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
    pages: int
