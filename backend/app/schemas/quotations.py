"""Phase 5: Quotation, offer, order and notification schemas.

Monetary amounts are decimals; schemas validate input with extra="forbid" and
shape output separately from ORM models.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.listing import QuantityUnit
from app.models.quotations import (
    NotificationStatus,
    NotificationType,
    OfferStatus,
    OrderStatus,
    QuoteRequestStatus,
)
from app.schemas.listing import CurrencyCode, MoneyAmount, PositiveQuantity


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


# ---------------------------------------------------------------------------
# Quote requests
# ---------------------------------------------------------------------------


class QuoteRequestCreate(_StrictModel):
    seller_organisation_id: UUID
    supply_listing_id: UUID
    demand_listing_id: UUID
    match_result_id: UUID | None = None
    match_decision_id: UUID | None = None
    requested_quantity: PositiveQuantity
    target_price: MoneyAmount = None
    currency: CurrencyCode = "INR"
    delivery_terms: str = Field(min_length=1, max_length=2000)
    requested_delivery_date: date
    additional_requirements: str | None = Field(default=None, max_length=4000)
    expiry_date: datetime

    @model_validator(mode="after")
    def _expiry_and_delivery_consistent(self) -> QuoteRequestCreate:
        if self.expiry_date <= datetime.now().astimezone():
            raise ValueError("expiry_date must be in the future")
        if self.expiry_date.date() < self.requested_delivery_date:
            raise ValueError(
                "expiry_date must be on or after the requested delivery date"
            )
        return self


class QuoteRequestPublic(_StrictModel):
    id: UUID
    organisation_id: UUID
    seller_organisation_id: UUID
    supply_listing_id: UUID
    demand_listing_id: UUID
    match_result_id: UUID | None
    match_decision_id: UUID | None
    requested_quantity: Decimal
    target_price: Decimal | None
    currency: str
    delivery_terms: str
    requested_delivery_date: date
    additional_requirements: str | None
    expiry_date: datetime
    status: QuoteRequestStatus
    version: int
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Quote request actions
# ---------------------------------------------------------------------------


class QuoteRequestSubmit(_StrictModel):
    """Submission moves DRAFT -> SUBMITTED. No body fields required."""


class QuoteRequestCancel(_StrictModel):
    reason: str | None = Field(default=None, max_length=1000)


# ---------------------------------------------------------------------------
# Offers
# ---------------------------------------------------------------------------


class OfferRevisionCreate(_StrictModel):
    material_price: Decimal = Field(default=0, ge=0, max_digits=20, decimal_places=2)
    quantity: PositiveQuantity
    unit: QuantityUnit
    freight: Decimal = Field(default=0, ge=0, max_digits=20, decimal_places=2)
    handling: Decimal = Field(default=0, ge=0, max_digits=20, decimal_places=2)
    taxes: Decimal = Field(default=0, ge=0, max_digits=20, decimal_places=2)
    supplier_contribution: Decimal = Field(
        default=0, ge=0, max_digits=20, decimal_places=2
    )
    total_estimated_price: Decimal = Field(ge=0, max_digits=20, decimal_places=2)
    currency: CurrencyCode = "INR"
    delivery_terms: str | None = Field(default=None, max_length=2000)
    validity_days: int | None = Field(default=None, ge=1)
    expires_at: datetime | None = None
    additional_conditions: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def _total_consistent(self) -> OfferRevisionCreate:
        components = (
            self.material_price
            + self.freight
            + self.handling
            + self.taxes
            - self.supplier_contribution
        )
        if self.total_estimated_price != components:
            raise ValueError(
                "total_estimated_price must equal material_price + freight + handling + taxes - supplier_contribution"
            )
        return self


class OfferRevisionPublic(_StrictModel):
    id: UUID
    quote_request_id: UUID
    organisation_id: UUID
    revision_number: int
    supersedes_revision_id: UUID | None
    status: OfferStatus
    material_price: Decimal
    quantity: Decimal
    unit: QuantityUnit
    freight: Decimal
    handling: Decimal
    taxes: Decimal
    supplier_contribution: Decimal
    total_estimated_price: Decimal
    currency: str
    delivery_terms: str | None
    validity_days: int | None
    expires_at: datetime | None
    additional_conditions: str | None
    submitted_by_user_id: UUID | None
    submitted_at: datetime | None
    accepted_by_user_id: UUID | None
    accepted_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime

    @property
    def price_breakdown(self) -> dict[str, str]:
        return {
            "material_price": str(self.material_price),
            "freight": str(self.freight),
            "handling": str(self.handling),
            "taxes": str(self.taxes),
            "supplier_contribution": str(self.supplier_contribution),
            "total_estimated_price": str(self.total_estimated_price),
            "currency": self.currency,
        }


# ---------------------------------------------------------------------------
# Offer actions
# ---------------------------------------------------------------------------


class OfferSubmit(_StrictModel):
    """Submits a DRAFT revision as SUBMITTED. No body fields required."""


class OfferAccept(_StrictModel):
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class OfferReject(_StrictModel):
    reason: str | None = Field(default=None, max_length=1000)


class OfferWithdraw(_StrictModel):
    reason: str | None = Field(default=None, max_length=1000)


class OfferCounteroffer(_StrictModel):
    """Seller-issued revised terms (new revision, previous is SUPERSEDED)."""

    material_price: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=2
    )
    quantity: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=4
    )
    unit: QuantityUnit | None = None
    freight: Decimal | None = Field(default=None, ge=0, max_digits=20, decimal_places=2)
    handling: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=2
    )
    taxes: Decimal | None = Field(default=None, ge=0, max_digits=20, decimal_places=2)
    supplier_contribution: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=2
    )
    total_estimated_price: Decimal | None = Field(
        default=None, ge=0, max_digits=20, decimal_places=2
    )
    currency: CurrencyCode | None = None
    delivery_terms: str | None = Field(default=None, max_length=2000)
    validity_days: int | None = Field(default=None, ge=1)
    expires_at: datetime | None = None
    additional_conditions: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def _total_consistent_when_provided(self) -> OfferCounteroffer:
        if self.total_estimated_price is None:
            return self
        components = sum(
            [
                self.material_price or Decimal(0),
                self.freight or Decimal(0),
                self.handling or Decimal(0),
                self.taxes or Decimal(0),
                -(self.supplier_contribution or Decimal(0)),
            ]
        )
        if self.total_estimated_price != components:
            raise ValueError(
                "total_estimated_price must equal material_price + freight + handling + taxes - supplier_contribution"
            )
        return self


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


class OrderPublic(_StrictModel):
    id: UUID
    organisation_id: UUID
    buyer_organisation_id: UUID
    seller_organisation_id: UUID
    quote_request_id: UUID | None
    offer_id: UUID | None
    offer_revision_number: int
    supply_listing_id: UUID
    demand_listing_id: UUID
    material_profile_id: UUID
    material_profile_version: str
    assessment_snapshot: dict[str, Any]
    evidence_references: list[dict[str, Any]]
    compliance_references: list[dict[str, Any]]
    quantity: Decimal
    quantity_unit: QuantityUnit
    price_breakdown: dict[str, Any]
    delivery_terms: str
    requested_delivery_date: date
    status: OrderStatus
    version: int
    created_at: datetime
    updated_at: datetime


class OrderCreateFromOffer(_StrictModel):
    """Create an order by accepting an offer (idempotent via idempotency key)."""

    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class OrderTransition(_StrictModel):
    """Transition an order through its lifecycle."""

    to_status: OrderStatus
    comment: str | None = Field(default=None, max_length=1000)


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------


class NotificationEventRead(_StrictModel):
    id: UUID
    organisation_id: UUID
    actor_user_id: UUID | None
    actor_organisation_id: UUID
    type: NotificationType
    entity_type: str
    entity_id: UUID | None
    payload: dict[str, Any]
    status: NotificationStatus
    attempts: int
    max_attempts: int
    last_error: str | None
    created_at: datetime
    sent_at: datetime | None


class NotificationDeliveryRead(_StrictModel):
    id: UUID
    notification_event_id: UUID
    organisation_id: UUID
    channel: str
    attempt_no: int
    status: str
    error: str | None
    created_at: datetime


# ---------------------------------------------------------------------------
# List responses
# ---------------------------------------------------------------------------


class ListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[Any]
    total: int
    page: int
    page_size: int
    pages: int


__all__ = [
    "ListResponse",
    "NotificationDeliveryRead",
    "NotificationEventRead",
    "OfferAccept",
    "OfferCounteroffer",
    "OfferReject",
    "OfferRevisionCreate",
    "OfferRevisionPublic",
    "OfferStatus",
    "OfferSubmit",
    "OfferWithdraw",
    "OrderCreateFromOffer",
    "OrderPublic",
    "OrderStatus",
    "OrderTransition",
    "QuoteRequestCancel",
    "QuoteRequestCreate",
    "QuoteRequestPublic",
    "QuoteRequestStatus",
    "QuoteRequestSubmit",
]
