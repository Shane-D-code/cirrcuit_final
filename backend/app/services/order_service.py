"""Phase 5: Order service.

Orders are created from accepted offer revisions and freeze the accepted
commercial terms (price breakdown, delivery terms, evidence and compliance
references, material profile version, assessment snapshot). Order status
follows a validated state machine; every transition is authorised, audited and
appended to order status history (orders are otherwise immutable).
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.listing import DemandListing, SupplyListing
from app.models.matching import MatchResult
from app.models.material_profile import MaterialProfile
from app.models.quotations import (
    ORDER_TRANSITION_ACTORS,
    OfferRevision,
    OfferStatus,
    Order,
    OrderStatus,
    OrderStatusHistory,
    QuoteRequest,
    QuoteRequestStatus,
    is_allowed_order_transition,
    order_transition_action,
)
from app.models.user import User
from app.repositories.quotation_repository import (
    NotificationRepository,
    OfferRevisionRepository,
    OrderRepository,
    OrderStatusHistoryRepository,
    QuoteRequestRepository,
)
from app.services.audit_service import record_audit_event
from app.services.notification_service import NotificationService


class OrderService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._orders = OrderRepository(session)
        self._order_history = OrderStatusHistoryRepository(session)
        self._offers = OfferRevisionRepository(session)
        self._quotes = QuoteRequestRepository(session)
        self._notifications = NotificationRepository(session)
        self._notification_service = NotificationService(session)

    # -- create --

    def create_order_from_offer(
        self,
        *,
        actor_user: User,
        offer_id: UUID,
        idempotency_key: str | None = None,
    ) -> Order:
        """Accept an offer and create exactly one order (idempotent).

        The offer row is locked for update so concurrent acceptances serialize;
        the unique constraint on orders.offer_id guards against duplicate
        creation. Duplicate acceptance returns the existing order.
        """
        offer = self._offers.lock_for_update(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        quote = offer.quote_request
        if quote is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")

        # Idempotency: an order for this offer already exists. Check first so a
        # duplicate acceptance returns the existing order even though the offer
        # is no longer SUBMITTED (the first acceptance flipped it to ACCEPTED).
        existing = self._orders.get_by_offer_id(offer.id)
        if existing is not None:
            self._session.refresh(existing)
            return existing

        if offer.status_enum != OfferStatus.SUBMITTED:
            raise ValidationError(
                "offer_not_submitted", "Only a submitted offer can be accepted."
            )
        if quote.status_enum != QuoteRequestStatus.SUBMITTED:
            raise ValidationError(
                "quote_request_not_open",
                "The quote request is no longer open.",
            )
        now = datetime.now(UTC)
        if offer.expires_at is not None and offer.expires_at <= now:
            raise ValidationError("offer_expired", "The offer has expired.")
        if quote.is_expired:
            raise ValidationError(
                "quote_request_expired", "The quote request has expired."
            )

        supply_listing = quote.supply_listing
        demand_listing = quote.demand_listing
        material_profile = self._session.get(
            MaterialProfile, supply_listing.material_profile_id
        )
        if material_profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        assessment_snapshot: dict[str, Any] = {}
        evidence_references: list[dict[str, Any]] = []
        compliance_references: list[dict[str, Any]] = []
        material_profile_version = str(
            getattr(material_profile, "profile_version", "1.0") or "1.0"
        )
        if quote.match_result_id:
            match_result = self._session.get(MatchResult, quote.match_result_id)
            if match_result is not None:
                assessment_snapshot = dict(match_result.material_profile_snapshot or {})
                evidence_references = list(match_result.evidence_inspector or [])
                material_profile_version = str(match_result.assessment_version)
        if supply_listing.supporting_evidence:
            evidence_references.append(
                {
                    "source": "supply_listing.supporting_evidence",
                    "data": supply_listing.supporting_evidence,
                }
            )
        if demand_listing.supporting_specifications:
            compliance_references.append(
                {
                    "source": "demand_listing.supporting_specifications",
                    "data": demand_listing.supporting_specifications,
                }
            )
        if demand_listing.required_permits_or_compliance:
            compliance_references.append(
                {
                    "source": "demand_listing.required_permits_or_compliance",
                    "data": demand_listing.required_permits_or_compliance,
                }
            )

        price_breakdown = {
            **offer.price_breakdown,
            "quoted_quantity": str(offer.quantity),
            "quoted_unit": offer.unit,
        }

        try:
            order = self._create_frozen_order(
                actor_user=actor_user,
                buyer_organisation_id=quote.organisation_id,
                seller_organisation_id=quote.seller_organisation_id,
                quote_request=quote,
                offer=offer,
                supply_listing=supply_listing,
                demand_listing=demand_listing,
                material_profile=material_profile,
                material_profile_version=material_profile_version,
                assessment_snapshot=assessment_snapshot,
                evidence_references=evidence_references,
                compliance_references=compliance_references,
                quantity=offer.quantity,
                delivery_terms=offer.delivery_terms or quote.delivery_terms,
                requested_delivery_date=quote.requested_delivery_date,
                price_breakdown=price_breakdown,
            )
        except Exception:
            # Another transaction may have created the order first (unique
            # constraint on orders.offer_id). Return it instead of failing.
            existing = self._orders.get_by_offer_id(offer.id)
            if existing is not None:
                self._session.refresh(existing)
                return existing
            raise

        self._accept_offer_locked(offer, actor_user, now)
        self._award_quote_request(quote, actor_user, now)

        self._notification_service.publish_event(
            organisation_id=quote.organisation_id,
            actor_user_id=actor_user.id,
            actor_organisation_id=actor_user.organisation_id,
            type="ORDER_CREATED",
            entity_type="order",
            entity_id=order.id,
            payload={
                "order_id": str(order.id),
                "offer_id": str(offer.id),
                "revision_number": offer.revision_number,
                "buyer_organisation_id": str(quote.organisation_id),
                "seller_organisation_id": str(quote.seller_organisation_id),
            },
        )
        self._notification_service.publish_event(
            organisation_id=quote.seller_organisation_id,
            actor_user_id=actor_user.id,
            actor_organisation_id=actor_user.organisation_id,
            type="OFFER_ACCEPTED",
            entity_type="offer",
            entity_id=offer.id,
            payload={
                "order_id": str(order.id),
                "offer_id": str(offer.id),
                "quote_request_id": str(quote.id),
                "buyer_organisation_id": str(quote.organisation_id),
            },
        )
        self._session.flush()
        self._session.refresh(order)
        return order

    def create_draft_order(
        self,
        *,
        actor_user: User,
        buyer_organisation_id: UUID,
        seller_organisation_id: UUID,
        quantity: Decimal,
        delivery_terms: str,
        requested_delivery_date,
        supply_listing: SupplyListing,
        demand_listing: DemandListing,
        material_profile: MaterialProfile,
        material_profile_version: str | None = None,
        assessment_snapshot: dict[str, Any] | None = None,
        evidence_references: list[dict[str, Any]] | None = None,
        compliance_references: list[dict[str, Any]] | None = None,
        price_breakdown: dict[str, Any] | None = None,
    ) -> Order:
        """Create a DRAFT order (supports the full state machine in tests)."""
        if quantity <= 0:
            raise ValidationError(
                "invalid_quantity", "Order quantity must be positive."
            )
        if not delivery_terms:
            raise ValidationError(
                "invalid_delivery_terms", "Delivery terms are required."
            )

        order = Order(
            organisation_id=buyer_organisation_id,
            buyer_organisation_id=buyer_organisation_id,
            seller_organisation_id=seller_organisation_id,
            supply_listing_id=supply_listing.id,
            demand_listing_id=demand_listing.id,
            material_profile_id=material_profile.id,
            material_profile_version=material_profile_version or "1.0",
            assessment_snapshot=assessment_snapshot or {},
            evidence_references=evidence_references or [],
            compliance_references=compliance_references or [],
            quantity=quantity,
            quantity_unit=supply_listing.quantity_unit,
            price_breakdown=price_breakdown or {},
            delivery_terms=delivery_terms,
            requested_delivery_date=requested_delivery_date,
            status=OrderStatus.DRAFT.value,
        )
        self._orders.add(order)
        self._record_history(
            order,
            from_status=None,
            actor_user=actor_user,
            action="order.created",
        )
        record_audit_event(
            self._session,
            organisation_id=buyer_organisation_id,
            actor_user_id=actor_user.id,
            action="order.created",
            entity_type="order",
            entity_id=order.id,
            metadata={
                "buyer_organisation_id": str(buyer_organisation_id),
                "seller_organisation_id": str(seller_organisation_id),
                "status": OrderStatus.DRAFT.value,
            },
        )
        self._session.flush()
        return order

    # -- lifecycle transitions --

    def transition_order(
        self,
        *,
        actor_user: User,
        order_id: UUID,
        to_status: str,
        comment: str | None = None,
    ) -> Order:
        order = self._orders.get_by_id_for_update(order_id)
        if order is None:
            raise NotFoundError("order_not_found", "Order not found.")
        if actor_user.organisation_id not in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only transition orders for your organisation.",
            )

        from_status = OrderStatus(order.status)
        try:
            to_status_enum = OrderStatus(to_status)
        except ValueError:
            raise ValidationError("invalid_status", "Unknown order status.")

        if not is_allowed_order_transition(from_status, to_status_enum):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move order from {from_status.value} to {to_status_enum.value}.",
            )

        allowed_actors = ORDER_TRANSITION_ACTORS.get(
            (from_status, to_status_enum), set()
        )
        if not self._actor_permitted(
            allowed_actors,
            actor_user.organisation_id,
            order.buyer_organisation_id,
            order.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                f"Only {', '.join(sorted(allowed_actors))} may perform this transition.",
            )

        metadata: dict[str, Any] = {
            "from_status": from_status.value,
            "to_status": to_status_enum.value,
        }
        if comment:
            metadata["comment"] = comment

        order.status = to_status_enum.value
        order.version = (order.version or 0) + 1
        self._orders.save(order)
        self._record_history(
            order,
            from_status=from_status,
            actor_user=actor_user,
            action=order_transition_action(from_status, to_status_enum),
            metadata=metadata,
        )

        record_audit_event(
            self._session,
            organisation_id=actor_user.organisation_id,
            actor_user_id=actor_user.id,
            action="order.status_changed",
            entity_type="order",
            entity_id=order.id,
            metadata=metadata,
        )

        if to_status_enum == OrderStatus.CANCELLED:
            self._notify_order_cancelled(order, actor_user)

        self._session.commit()
        self._session.refresh(order)
        return order

    def get_order(self, actor_user: User, order_id: UUID) -> Order:
        order = self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("order_not_found", "Order not found.")
        if actor_user.organisation_id not in (
            order.buyer_organisation_id,
            order.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view orders for your organisation.",
            )
        return order

    def list_for_organisation(
        self,
        actor_user: User,
        *,
        role: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        return self._orders.list_for_organisation(
            actor_user.organisation_id,
            role=role,
            status=status,
            page=page,
            page_size=page_size,
        )

    def get_order_history(self, order_id: UUID):
        return self._order_history.list_for_order(order_id)

    # -- internal helpers --

    def _create_frozen_order(
        self,
        *,
        actor_user: User,
        buyer_organisation_id: UUID,
        seller_organisation_id: UUID,
        quote_request: QuoteRequest,
        offer: OfferRevision,
        supply_listing: SupplyListing,
        demand_listing: DemandListing,
        material_profile: MaterialProfile,
        material_profile_version: str,
        assessment_snapshot: dict[str, Any],
        evidence_references: list[dict[str, Any]],
        compliance_references: list[dict[str, Any]],
        quantity: Decimal,
        delivery_terms: str,
        requested_delivery_date,
        price_breakdown: dict[str, Any],
    ) -> Order:
        order = Order(
            organisation_id=buyer_organisation_id,
            buyer_organisation_id=buyer_organisation_id,
            seller_organisation_id=seller_organisation_id,
            quote_request_id=quote_request.id,
            offer_id=offer.id,
            offer_revision_number=offer.revision_number,
            supply_listing_id=supply_listing.id,
            demand_listing_id=demand_listing.id,
            material_profile_id=material_profile.id,
            material_profile_version=material_profile_version,
            assessment_snapshot=assessment_snapshot,
            evidence_references=evidence_references,
            compliance_references=compliance_references,
            quantity=quantity,
            quantity_unit=offer.unit,
            price_breakdown=price_breakdown,
            delivery_terms=delivery_terms,
            requested_delivery_date=requested_delivery_date,
            status=OrderStatus.ACCEPTED.value,
        )
        self._orders.add(order)
        self._record_history(
            order,
            from_status=None,
            actor_user=actor_user,
            action="order.created",
        )
        record_audit_event(
            self._session,
            organisation_id=buyer_organisation_id,
            actor_user_id=actor_user.id,
            action="order.created",
            entity_type="order",
            entity_id=order.id,
            metadata={
                "buyer_organisation_id": str(buyer_organisation_id),
                "seller_organisation_id": str(seller_organisation_id),
                "offer_id": str(offer.id),
                "status": OrderStatus.ACCEPTED.value,
            },
        )
        return order

    def _record_history(
        self,
        order: Order,
        *,
        from_status: OrderStatus | None,
        actor_user: User,
        action: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        history = OrderStatusHistory(
            order_id=order.id,
            organisation_id=order.organisation_id,
            from_status=from_status.value if from_status else None,
            to_status=order.status,
            actor_user_id=actor_user.id,
            actor_organisation_id=actor_user.organisation_id,
            action=action,
            event_metadata=metadata or {},
        )
        self._order_history.add(history)

    def _actor_permitted(
        self,
        allowed_actors: set[str],
        actor_org: UUID,
        buyer_org: UUID,
        seller_org: UUID,
    ) -> bool:
        if "system" in allowed_actors:
            return True
        if "buyer" in allowed_actors and actor_org == buyer_org:
            return True
        return "seller" in allowed_actors and actor_org == seller_org

    def _accept_offer_locked(
        self, offer: OfferRevision, actor_user: User, at: datetime
    ) -> None:
        offer.status = OfferStatus.ACCEPTED.value
        offer.accepted_by_user_id = actor_user.id
        offer.accepted_at = at
        offer.version = (offer.version or 0) + 1
        self._offers.save(offer)
        record_audit_event(
            self._session,
            organisation_id=offer.organisation_id,
            actor_user_id=actor_user.id,
            action="offer.accepted",
            entity_type="offer",
            entity_id=offer.id,
            metadata={"accepted_at": at.isoformat()},
        )

    def _award_quote_request(
        self, quote: QuoteRequest, actor_user: User, at: datetime
    ) -> None:
        quote.status = QuoteRequestStatus.AWARDED.value
        quote.version = (quote.version or 0) + 1
        self._quotes.save(quote)
        record_audit_event(
            self._session,
            organisation_id=quote.organisation_id,
            actor_user_id=actor_user.id,
            action="quote_request.awarded",
            entity_type="quote_request",
            entity_id=quote.id,
            metadata={"awarded_at": at.isoformat()},
        )

    def _notify_order_cancelled(self, order: Order, actor_user: User) -> None:
        for org_id in {order.buyer_organisation_id, order.seller_organisation_id}:
            self._notification_service.publish_event(
                organisation_id=org_id,
                actor_user_id=actor_user.id,
                actor_organisation_id=actor_user.organisation_id,
                type="ORDER_CANCELLED",
                entity_type="order",
                entity_id=order.id,
                payload={
                    "order_id": str(order.id),
                    "cancelled_by_organisation_id": str(actor_user.organisation_id),
                },
            )


__all__ = ["OrderService"]
