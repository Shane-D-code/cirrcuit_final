"""Phase 5: Commercial transaction lifecycle models.

Quote requests, offer revisions and orders with frozen commercial snapshots.
All tables carry ``organisation_id`` and are protected by PostgreSQL row-level
security (installed in migration 0017).

No payment gateway is introduced in the first release; commercial agreement is
established by offer acceptance and order creation only.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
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
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.listing import DemandListing, QuantityUnit, SupplyListing
from app.models.matching import MatchDecision, MatchResult
from app.models.material_profile import MaterialProfile
from app.models.organisation import Organisation


class QuoteRequestStatus(StrEnum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    AWARDED = "AWARDED"


class OfferStatus(StrEnum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    EXPIRED = "EXPIRED"
    SUPERSEDED = "SUPERSEDED"


class OrderStatus(StrEnum):
    DRAFT = "DRAFT"
    OFFERED = "OFFERED"
    ACCEPTED = "ACCEPTED"
    SCHEDULED = "SCHEDULED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    RECEIVED = "RECEIVED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"
    DISPUTED = "DISPUTED"


class NotificationType(StrEnum):
    QUOTE_RECEIVED = "QUOTE_RECEIVED"
    OFFER_SUBMITTED = "OFFER_SUBMITTED"
    COUNTEROFFER_RECEIVED = "COUNTEROFFER_RECEIVED"
    OFFER_ACCEPTED = "OFFER_ACCEPTED"
    OFFER_EXPIRED = "OFFER_EXPIRED"
    ORDER_CREATED = "ORDER_CREATED"
    ORDER_CANCELLED = "ORDER_CANCELLED"


class NotificationStatus(StrEnum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


# ---------------------------------------------------------------------------
# Allowed lifecycle transitions
# ---------------------------------------------------------------------------
# Key = current status, Value = set of statuses that may follow.

ALLOWED_QUOTE_REQUEST_TRANSITIONS: dict[QuoteRequestStatus, set[QuoteRequestStatus]] = {
    QuoteRequestStatus.DRAFT: {
        QuoteRequestStatus.SUBMITTED,
        QuoteRequestStatus.CANCELLED,
        QuoteRequestStatus.EXPIRED,
    },
    QuoteRequestStatus.SUBMITTED: {
        QuoteRequestStatus.AWARDED,
        QuoteRequestStatus.EXPIRED,
        QuoteRequestStatus.CANCELLED,
    },
    QuoteRequestStatus.AWARDED: set(),
    QuoteRequestStatus.EXPIRED: set(),
    QuoteRequestStatus.CANCELLED: set(),
}

QUOTE_REQUEST_TRANSITION_ACTIONS: dict[
    tuple[QuoteRequestStatus, QuoteRequestStatus], str
] = {
    (QuoteRequestStatus.DRAFT, QuoteRequestStatus.SUBMITTED): "quote_request.submitted",
    (QuoteRequestStatus.DRAFT, QuoteRequestStatus.CANCELLED): "quote_request.cancelled",
    (QuoteRequestStatus.DRAFT, QuoteRequestStatus.EXPIRED): "quote_request.expired",
    (QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.AWARDED): "quote_request.awarded",
    (QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.EXPIRED): "quote_request.expired",
    (
        QuoteRequestStatus.SUBMITTED,
        QuoteRequestStatus.CANCELLED,
    ): "quote_request.cancelled",
}


def is_allowed_quote_request_transition(
    from_status: QuoteRequestStatus, to_status: QuoteRequestStatus
) -> bool:
    return to_status in ALLOWED_QUOTE_REQUEST_TRANSITIONS.get(from_status, set())


def quote_request_transition_action(
    from_status: QuoteRequestStatus, to_status: QuoteRequestStatus
) -> str:
    return QUOTE_REQUEST_TRANSITION_ACTIONS.get(
        (from_status, to_status), "quote_request.status_changed"
    )


ALLOWED_OFFER_TRANSITIONS: dict[OfferStatus, set[OfferStatus]] = {
    OfferStatus.DRAFT: {
        OfferStatus.SUBMITTED,
        OfferStatus.WITHDRAWN,
    },
    OfferStatus.SUBMITTED: {
        OfferStatus.ACCEPTED,
        OfferStatus.REJECTED,
        OfferStatus.WITHDRAWN,
        OfferStatus.EXPIRED,
        OfferStatus.SUPERSEDED,
    },
    OfferStatus.ACCEPTED: set(),
    OfferStatus.REJECTED: set(),
    OfferStatus.WITHDRAWN: set(),
    OfferStatus.EXPIRED: set(),
    OfferStatus.SUPERSEDED: set(),
}

OFFER_TRANSITION_ACTIONS: dict[tuple[OfferStatus, OfferStatus], str] = {
    (OfferStatus.DRAFT, OfferStatus.SUBMITTED): "offer.submitted",
    (OfferStatus.DRAFT, OfferStatus.WITHDRAWN): "offer.withdrawn",
    (OfferStatus.SUBMITTED, OfferStatus.ACCEPTED): "offer.accepted",
    (OfferStatus.SUBMITTED, OfferStatus.REJECTED): "offer.rejected",
    (OfferStatus.SUBMITTED, OfferStatus.WITHDRAWN): "offer.withdrawn",
    (OfferStatus.SUBMITTED, OfferStatus.EXPIRED): "offer.expired",
    (OfferStatus.SUBMITTED, OfferStatus.SUPERSEDED): "offer.superseded",
}


def is_allowed_offer_transition(
    from_status: OfferStatus, to_status: OfferStatus
) -> bool:
    return to_status in ALLOWED_OFFER_TRANSITIONS.get(from_status, set())


def offer_transition_action(from_status: OfferStatus, to_status: OfferStatus) -> str:
    return OFFER_TRANSITION_ACTIONS.get(
        (from_status, to_status), "offer.status_changed"
    )


# Order lifecycle: DRAFT -> OFFERED -> ACCEPTED -> SCHEDULED -> IN_TRANSIT ->
# DELIVERED -> RECEIVED -> CLOSED, with CANCELLED and DISPUTED exit ramps.

ALLOWED_ORDER_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.DRAFT: {
        OrderStatus.OFFERED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.OFFERED: {
        OrderStatus.ACCEPTED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.ACCEPTED: {
        OrderStatus.SCHEDULED,
        OrderStatus.CANCELLED,
        OrderStatus.DISPUTED,
    },
    OrderStatus.SCHEDULED: {
        OrderStatus.IN_TRANSIT,
        OrderStatus.CANCELLED,
        OrderStatus.DISPUTED,
    },
    OrderStatus.IN_TRANSIT: {
        OrderStatus.DELIVERED,
        OrderStatus.DISPUTED,
    },
    OrderStatus.DELIVERED: {
        OrderStatus.RECEIVED,
        OrderStatus.DISPUTED,
    },
    OrderStatus.RECEIVED: {
        OrderStatus.CLOSED,
        OrderStatus.DISPUTED,
    },
    OrderStatus.DISPUTED: {
        OrderStatus.CLOSED,
    },
    OrderStatus.CLOSED: set(),
    OrderStatus.CANCELLED: set(),
}

ORDER_TRANSITION_ACTIONS: dict[tuple[OrderStatus, OrderStatus], str] = {
    (OrderStatus.DRAFT, OrderStatus.OFFERED): "order.offered",
    (OrderStatus.DRAFT, OrderStatus.CANCELLED): "order.cancelled",
    (OrderStatus.OFFERED, OrderStatus.ACCEPTED): "order.accepted",
    (OrderStatus.OFFERED, OrderStatus.CANCELLED): "order.cancelled",
    (OrderStatus.ACCEPTED, OrderStatus.SCHEDULED): "order.scheduled",
    (OrderStatus.ACCEPTED, OrderStatus.CANCELLED): "order.cancelled",
    (OrderStatus.ACCEPTED, OrderStatus.DISPUTED): "order.disputed",
    (OrderStatus.SCHEDULED, OrderStatus.IN_TRANSIT): "order.dispatched",
    (OrderStatus.SCHEDULED, OrderStatus.CANCELLED): "order.cancelled",
    (OrderStatus.SCHEDULED, OrderStatus.DISPUTED): "order.disputed",
    (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED): "order.delivered",
    (OrderStatus.IN_TRANSIT, OrderStatus.DISPUTED): "order.disputed",
    (OrderStatus.DELIVERED, OrderStatus.RECEIVED): "order.received",
    (OrderStatus.DELIVERED, OrderStatus.DISPUTED): "order.disputed",
    (OrderStatus.RECEIVED, OrderStatus.CLOSED): "order.closed",
    (OrderStatus.RECEIVED, OrderStatus.DISPUTED): "order.disputed",
    (OrderStatus.DISPUTED, OrderStatus.CLOSED): "order.dispute_closed",
}


def is_allowed_order_transition(
    from_status: OrderStatus, to_status: OrderStatus
) -> bool:
    return to_status in ALLOWED_ORDER_TRANSITIONS.get(from_status, set())


def order_transition_action(from_status: OrderStatus, to_status: OrderStatus) -> str:
    return ORDER_TRANSITION_ACTIONS.get(
        (from_status, to_status), "order.status_changed"
    )


# ---------------------------------------------------------------------------
# Transition authorisation: which organisation (actor) may perform each
# transition, keyed by (from_status, to_status).
# ---------------------------------------------------------------------------

QUOTE_REQUEST_TRANSITION_ACTORS: dict[
    tuple[QuoteRequestStatus, QuoteRequestStatus], set[str]
] = {
    (QuoteRequestStatus.DRAFT, QuoteRequestStatus.SUBMITTED): {"buyer"},
    (QuoteRequestStatus.DRAFT, QuoteRequestStatus.CANCELLED): {"buyer"},
    (QuoteRequestStatus.DRAFT, QuoteRequestStatus.EXPIRED): {"system"},
    (QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.AWARDED): {"buyer"},
    (QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.EXPIRED): {"system"},
    (QuoteRequestStatus.SUBMITTED, QuoteRequestStatus.CANCELLED): {"buyer"},
}

OFFER_TRANSITION_ACTORS: dict[tuple[OfferStatus, OfferStatus], set[str]] = {
    (OfferStatus.DRAFT, OfferStatus.SUBMITTED): {"seller"},
    (OfferStatus.DRAFT, OfferStatus.WITHDRAWN): {"seller"},
    (OfferStatus.SUBMITTED, OfferStatus.ACCEPTED): {"buyer"},
    (OfferStatus.SUBMITTED, OfferStatus.REJECTED): {"buyer"},
    (OfferStatus.SUBMITTED, OfferStatus.WITHDRAWN): {"seller"},
    (OfferStatus.SUBMITTED, OfferStatus.EXPIRED): {"system"},
    (OfferStatus.SUBMITTED, OfferStatus.SUPERSEDED): {"seller"},
}

ORDER_TRANSITION_ACTORS: dict[tuple[OrderStatus, OrderStatus], set[str]] = {
    (OrderStatus.DRAFT, OrderStatus.OFFERED): {"buyer"},
    (OrderStatus.DRAFT, OrderStatus.CANCELLED): {"buyer"},
    (OrderStatus.OFFERED, OrderStatus.ACCEPTED): {"buyer"},
    (OrderStatus.OFFERED, OrderStatus.CANCELLED): {"buyer"},
    (OrderStatus.ACCEPTED, OrderStatus.SCHEDULED): {"seller", "buyer"},
    (OrderStatus.ACCEPTED, OrderStatus.CANCELLED): {"seller", "buyer"},
    (OrderStatus.ACCEPTED, OrderStatus.DISPUTED): {"seller", "buyer"},
    (OrderStatus.SCHEDULED, OrderStatus.IN_TRANSIT): {"seller"},
    (OrderStatus.SCHEDULED, OrderStatus.CANCELLED): {"seller", "buyer"},
    (OrderStatus.SCHEDULED, OrderStatus.DISPUTED): {"seller", "buyer"},
    (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED): {"seller"},
    (OrderStatus.IN_TRANSIT, OrderStatus.DISPUTED): {"seller", "buyer"},
    (OrderStatus.DELIVERED, OrderStatus.RECEIVED): {"buyer"},
    (OrderStatus.DELIVERED, OrderStatus.DISPUTED): {"seller", "buyer"},
    (OrderStatus.RECEIVED, OrderStatus.CLOSED): {"seller", "buyer"},
    (OrderStatus.RECEIVED, OrderStatus.DISPUTED): {"seller", "buyer"},
    (OrderStatus.DISPUTED, OrderStatus.CLOSED): {"seller", "buyer"},
}

PARTY_BUYER = "buyer"
PARTY_SELLER = "seller"
PARTY_SYSTEM = "system"


class QuoteRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A buyer's request for quotation from a seller on a supply/demand match."""

    __tablename__ = "quote_requests"
    __table_args__ = (
        CheckConstraint(
            "requested_quantity > 0",
            name="ck_quote_requests_requested_quantity_positive",
        ),
        CheckConstraint(
            "target_price IS NULL OR target_price >= 0",
            name="ck_quote_requests_target_price_non_negative",
        ),
        CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_quote_requests_currency_iso_3",
        ),
        CheckConstraint(
            "expiry_date > created_at",
            name="ck_quote_requests_expiry_after_created",
        ),
        Index("ix_quote_requests_organisation_id", "organisation_id"),
        Index("ix_quote_requests_seller_organisation_id", "seller_organisation_id"),
        Index("ix_quote_requests_status", "status"),
        Index("ix_quote_requests_supply_listing_id", "supply_listing_id"),
        Index("ix_quote_requests_demand_listing_id", "demand_listing_id"),
        Index("ix_quote_requests_expiry_date", "expiry_date"),
        Index(
            "ux_quote_requests_submitted_one_per_match",
            "supply_listing_id",
            "demand_listing_id",
            "organisation_id",
            "seller_organisation_id",
            postgresql_where=text("status IN ('DRAFT','SUBMITTED')"),
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Buyer organisation requesting the quotation.",
    )
    seller_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Seller organisation being asked to quote.",
    )
    supply_listing_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supply_listings.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    demand_listing_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("demand_listings.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    match_result_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_results.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    match_decision_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    requested_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    quantity_unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="quantity_unit",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    target_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, server_default=text("'INR'")
    )
    delivery_terms: Mapped[str] = mapped_column(Text, nullable=False)
    requested_delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    additional_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    expiry_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(
        Enum(
            QuoteRequestStatus,
            name="quote_request_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'DRAFT'::quote_request_status"),
        index=True,
        default=QuoteRequestStatus.DRAFT,
    )
    version: Mapped[int] = mapped_column(
        nullable=False,
        server_default=text("1"),
        default=1,
        comment="Optimistic concurrency version.",
    )
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    organisation: Mapped[Organisation] = relationship(
        foreign_keys="[QuoteRequest.organisation_id]"
    )
    seller_organisation: Mapped[Organisation] = relationship(
        foreign_keys="[QuoteRequest.seller_organisation_id]"
    )
    supply_listing: Mapped[SupplyListing] = relationship()
    demand_listing: Mapped[DemandListing] = relationship()
    match_result: Mapped[MatchResult | None] = relationship()
    match_decision: Mapped[MatchDecision | None] = relationship()
    offers: Mapped[list[OfferRevision]] = relationship(
        back_populates="quote_request",
        cascade="all, delete-orphan",
        order_by="OfferRevision.revision_number",
    )
    order: Mapped[Order | None] = relationship(
        back_populates="quote_request", uselist=False
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<QuoteRequest {self.id} status={self.status} buyer={self.organisation_id} seller={self.seller_organisation_id}>"

    @property
    def status_enum(self) -> QuoteRequestStatus:
        return QuoteRequestStatus(self.status)

    @property
    def is_expired(self) -> bool:
        return datetime.now().astimezone() > self.expiry_date

    @property
    def is_open(self) -> bool:
        return self.status in (
            QuoteRequestStatus.DRAFT.value,
            QuoteRequestStatus.SUBMITTED.value,
        )


class OfferRevision(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One immutable revision of a seller's offer on a quote request.

    Revisions are append-only: a new revision supersedes the previous one and
    previous negotiation terms are never overwritten.
    """

    __tablename__ = "offer_revisions"
    __table_args__ = (
        CheckConstraint(
            "revision_number >= 1",
            name="ck_offer_revisions_revision_number_positive",
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_offer_revisions_quantity_positive",
        ),
        CheckConstraint(
            "material_price >= 0",
            name="ck_offer_revisions_material_price_non_negative",
        ),
        CheckConstraint(
            "freight >= 0",
            name="ck_offer_revisions_freight_non_negative",
        ),
        CheckConstraint(
            "handling >= 0",
            name="ck_offer_revisions_handling_non_negative",
        ),
        CheckConstraint(
            "taxes >= 0",
            name="ck_offer_revisions_taxes_non_negative",
        ),
        CheckConstraint(
            "supplier_contribution >= 0",
            name="ck_offer_revisions_contribution_non_negative",
        ),
        CheckConstraint(
            "total_estimated_price >= 0",
            name="ck_offer_revisions_total_price_non_negative",
        ),
        CheckConstraint(
            "length(trim(currency)) = 3",
            name="ck_offer_revisions_currency_iso_3",
        ),
        CheckConstraint(
            "validity_days IS NULL OR validity_days > 0",
            name="ck_offer_revisions_validity_days_positive",
        ),
        Index("ix_offer_revisions_quote_request_id", "quote_request_id"),
        Index("ix_offer_revisions_organisation_id", "organisation_id"),
        Index("ix_offer_revisions_status", "status"),
        UniqueConstraint(
            "quote_request_id",
            "revision_number",
            name="uq_offer_revisions_quote_request_revision",
        ),
        Index(
            "ux_offer_revisions_one_submitted_per_quote_request",
            "quote_request_id",
            postgresql_where=text("status = 'SUBMITTED'"),
        ),
    )

    quote_request_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("quote_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Seller organisation that issued the offer.",
    )
    revision_number: Mapped[int] = mapped_column(nullable=False)
    supersedes_revision_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("offer_revisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        Enum(
            OfferStatus,
            name="offer_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'DRAFT'::offer_status"),
        index=True,
        default=OfferStatus.DRAFT,
    )
    material_price: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False, server_default=text("0"), default=Decimal(0)
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="quantity_unit",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    freight: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False, server_default=text("0"), default=Decimal(0)
    )
    handling: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False, server_default=text("0"), default=Decimal(0)
    )
    taxes: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False, server_default=text("0"), default=Decimal(0)
    )
    supplier_contribution: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False, server_default=text("0"), default=Decimal(0)
    )
    total_estimated_price: Mapped[Decimal] = mapped_column(
        Numeric(20, 2), nullable=False
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, server_default=text("'INR'")
    )
    delivery_terms: Mapped[str | None] = mapped_column(Text, nullable=True)
    validity_days: Mapped[int | None] = mapped_column(nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    additional_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    accepted_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    version: Mapped[int] = mapped_column(
        nullable=False,
        server_default=text("1"),
        default=1,
        comment="Optimistic concurrency version.",
    )

    quote_request: Mapped[QuoteRequest] = relationship(back_populates="offers")
    organisation: Mapped[Organisation] = relationship()
    supersedes: Mapped[OfferRevision | None] = relationship(
        remote_side="OfferRevision.id"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<OfferRevision {self.id} rev={self.revision_number} status={self.status}>"
        )

    @property
    def status_enum(self) -> OfferStatus:
        return OfferStatus(self.status)

    @property
    def is_current_submitted(self) -> bool:
        return self.status == OfferStatus.SUBMITTED.value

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


class Order(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A commercial order created from an accepted offer revision.

    Accepted commercial terms and referenced evidence versions are frozen at
    acceptance; historical orders never silently change when the underlying
    listing or offer changes.
    """

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_orders_quantity_positive",
        ),
        Index("ix_orders_organisation_id", "organisation_id"),
        Index("ix_orders_buyer_organisation_id", "buyer_organisation_id"),
        Index("ix_orders_seller_organisation_id", "seller_organisation_id"),
        Index("ix_orders_offer_id", "offer_id", unique=True),
        Index("ix_orders_status", "status"),
        Index("ix_orders_created_at", "created_at"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Buyer organisation owning the order (tenant scoping).",
    )
    buyer_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    seller_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quote_request_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("quote_requests.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    offer_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("offer_revisions.id", ondelete="RESTRICT"),
        nullable=True,
        unique=True,
        comment="Accepted offer revision. Exactly one order per offer.",
    )
    offer_revision_number: Mapped[int] = mapped_column(nullable=False)
    supply_listing_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supply_listings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    demand_listing_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("demand_listings.id", ondelete="RESTRICT"),
        nullable=False,
    )
    material_profile_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    material_profile_version: Mapped[str] = mapped_column(String(64), nullable=False)
    assessment_snapshot: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    evidence_references: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    compliance_references: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb"), default=list
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    quantity_unit: Mapped[str] = mapped_column(
        Enum(
            QuantityUnit,
            name="quantity_unit",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    price_breakdown: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    delivery_terms: Mapped[str] = mapped_column(Text, nullable=False)
    requested_delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(
            OrderStatus,
            name="order_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'ACCEPTED'::order_status"),
        index=True,
        default=OrderStatus.ACCEPTED,
    )
    version: Mapped[int] = mapped_column(
        nullable=False,
        server_default=text("1"),
        default=1,
        comment="Optimistic concurrency version.",
    )

    organisation: Mapped[Organisation] = relationship(
        foreign_keys="[Order.organisation_id]"
    )
    buyer_organisation: Mapped[Organisation] = relationship(
        foreign_keys="[Order.buyer_organisation_id]"
    )
    seller_organisation: Mapped[Organisation] = relationship(
        foreign_keys="[Order.seller_organisation_id]"
    )
    quote_request: Mapped[QuoteRequest | None] = relationship(back_populates="order")
    offer: Mapped[OfferRevision | None] = relationship()
    supply_listing: Mapped[SupplyListing] = relationship()
    demand_listing: Mapped[DemandListing] = relationship()
    material_profile: Mapped[MaterialProfile] = relationship()
    status_history: Mapped[list[OrderStatusHistory]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderStatusHistory.created_at",
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<Order {self.id} status={self.status} buyer={self.buyer_organisation_id}>"
        )

    @property
    def status_enum(self) -> OrderStatus:
        return OrderStatus(self.status)

    @property
    def is_terminal(self) -> bool:
        return self.status in (
            OrderStatus.CLOSED.value,
            OrderStatus.CANCELLED.value,
        )


class OrderStatusHistory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Append-only record of every order status transition."""

    __tablename__ = "order_status_history"
    __table_args__ = (
        Index("ix_order_status_history_order_id", "order_id"),
        Index("ix_order_status_history_org_created", "organisation_id", "created_at"),
    )

    order_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    event_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb"),
        default=dict,
    )

    order: Mapped[Order] = relationship(back_populates="status_history")


class NotificationEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Durable notification event record. Delivery is retried until SENT or
    max_attempts is exhausted; delivery attempts are idempotent."""

    __tablename__ = "notification_events"
    __table_args__ = (
        Index("ix_notification_events_org_created", "organisation_id", "created_at"),
        Index("ix_notification_events_status", "status"),
        Index("ix_notification_events_entity", "entity_type", "entity_id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Recipient organisation.",
    )
    actor_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    type: Mapped[str] = mapped_column(
        Enum(
            NotificationType,
            name="notification_type",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    payload: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    status: Mapped[str] = mapped_column(
        Enum(
            NotificationStatus,
            name="notification_status",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
        server_default=text("'PENDING'::notification_status"),
        index=True,
        default=NotificationStatus.PENDING,
    )
    channel: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'in_app'"), default="in_app"
    )
    recipient_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    attempts: Mapped[int] = mapped_column(
        nullable=False, server_default=text("0"), default=0
    )
    max_attempts: Mapped[int] = mapped_column(
        nullable=False, server_default=text("5"), default=5
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    deliveries: Mapped[list[NotificationDelivery]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class NotificationDelivery(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """One delivery attempt of a notification event (retry-safe, idempotent)."""

    __tablename__ = "notification_deliveries"
    __table_args__ = (
        Index("ix_notification_deliveries_event_id", "notification_event_id"),
        UniqueConstraint(
            "notification_event_id",
            "channel",
            "attempt_no",
            name="uq_notification_deliveries_event_channel_attempt",
        ),
    )

    notification_event_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("notification_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'in_app'")
    )
    attempt_no: Mapped[int] = mapped_column(nullable=False, server_default=text("1"))
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'sent'")
    )
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    event: Mapped[NotificationEvent] = relationship(back_populates="deliveries")


__all__ = [
    "ALLOWED_OFFER_TRANSITIONS",
    "ALLOWED_ORDER_TRANSITIONS",
    "ALLOWED_QUOTE_REQUEST_TRANSITIONS",
    "OFFER_TRANSITION_ACTIONS",
    "OFFER_TRANSITION_ACTORS",
    "ORDER_TRANSITION_ACTIONS",
    "ORDER_TRANSITION_ACTORS",
    "PARTY_BUYER",
    "PARTY_SELLER",
    "PARTY_SYSTEM",
    "QUOTE_REQUEST_TRANSITION_ACTIONS",
    "QUOTE_REQUEST_TRANSITION_ACTORS",
    "NotificationDelivery",
    "NotificationEvent",
    "NotificationStatus",
    "NotificationType",
    "OfferRevision",
    "OfferStatus",
    "Order",
    "OrderStatus",
    "OrderStatusHistory",
    "QuoteRequest",
    "QuoteRequestStatus",
    "is_allowed_offer_transition",
    "is_allowed_order_transition",
    "is_allowed_quote_request_transition",
    "offer_transition_action",
    "order_transition_action",
    "quote_request_transition_action",
]
