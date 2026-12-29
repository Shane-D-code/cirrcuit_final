"""Phase 5: Quote request and offer service.

Buyers request quotations from eligible supply listings; sellers respond with
structured, append-only offer revisions. Offer submission, acceptance,
rejection, counteroffer, withdrawal and expiry follow a validated state machine
in which every action identifies the acting user and organisation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.listing import DemandListing, ListingStatus, SupplyListing
from app.models.matching import MatchDecision, MatchResult
from app.models.organisation import Organisation
from app.models.quotations import (
    OfferRevision,
    OfferStatus,
    Order,
    QuoteRequest,
    QuoteRequestStatus,
    is_allowed_offer_transition,
    is_allowed_quote_request_transition,
    offer_transition_action,
    quote_request_transition_action,
)
from app.models.user import User
from app.repositories.quotation_repository import (
    OfferRevisionRepository,
    OrderRepository,
    QuoteRequestRepository,
)
from app.services.audit_service import record_audit_event
from app.services.notification_service import NotificationService
from app.services.order_service import OrderService


class QuoteRequestService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._quotes = QuoteRequestRepository(session)
        self._offers = OfferRevisionRepository(session)
        self._orders = OrderRepository(session)
        self._notification_service = NotificationService(session)
        self._order_service = OrderService(session)

    # -- quote requests --

    def create_quote_request(
        self,
        actor_user: User,
        *,
        seller_organisation_id: UUID,
        supply_listing_id: UUID,
        demand_listing_id: UUID,
        match_result_id: UUID | None = None,
        match_decision_id: UUID | None = None,
        requested_quantity: Decimal,
        target_price: Decimal | None = None,
        currency: str = "INR",
        delivery_terms: str,
        requested_delivery_date,
        additional_requirements: str | None = None,
        expiry_date,
    ) -> QuoteRequest:
        buyer_org_id = actor_user.organisation_id
        if seller_organisation_id == buyer_org_id:
            raise ValidationError(
                "same_organisation",
                "A buyer cannot request a quote from its own organisation.",
            )

        # Both parties must be verified to negotiate commercially.
        buyer = self._session.get(Organisation, buyer_org_id)
        if buyer is None or not buyer.is_verified:
            raise ValidationError(
                "buyer_not_verified", "Buyer organisation must be verified."
            )
        seller_verified = self._session.execute(
            text("SELECT circuit_org_is_verified(:org_id)"),
            {"org_id": seller_organisation_id},
        ).scalar_one()
        if not seller_verified:
            raise ValidationError(
                "seller_not_verified", "Seller organisation must be verified."
            )

        supply_listing = self._session.get(SupplyListing, supply_listing_id)
        if supply_listing is None:
            raise NotFoundError("supply_listing_not_found", "Supply listing not found.")
        if supply_listing.organisation_id != seller_organisation_id:
            raise NotFoundError("supply_listing_not_found", "Supply listing not found.")
        if supply_listing.status != ListingStatus.PUBLISHED.value:
            raise ValidationError(
                "supply_listing_not_published",
                "Quotes can only be requested from published supply listings.",
            )

        demand_listing = self._session.get(DemandListing, demand_listing_id)
        if demand_listing is None:
            raise NotFoundError("demand_listing_not_found", "Demand listing not found.")
        if demand_listing.organisation_id != buyer_org_id:
            raise NotFoundError("demand_listing_not_found", "Demand listing not found.")

        if match_result_id is not None:
            match_result = self._session.get(MatchResult, match_result_id)
            if match_result is None:
                raise NotFoundError("match_result_not_found", "Match result not found.")
            if match_result.organisation_id != buyer_org_id:
                raise ForbiddenError(
                    "insufficient_permissions",
                    "Match result must belong to your organisation.",
                )
            if (
                match_result.supply_listing_id != supply_listing_id
                or match_result.demand_listing_id != demand_listing_id
            ):
                raise ValidationError(
                    "match_result_mismatch",
                    "Match result does not reference the supply and demand listings.",
                )

        if match_decision_id is not None:
            match_decision = self._session.get(MatchDecision, match_decision_id)
            if match_decision is None:
                raise NotFoundError(
                    "match_decision_not_found", "Match decision not found."
                )
            if match_decision.organisation_id != buyer_org_id:
                raise ForbiddenError(
                    "insufficient_permissions",
                    "Match decision must belong to your organisation.",
                )

        # Idempotent reuse: an open quote request for this match already exists.
        open_request = (
            self._session.execute(
                select(QuoteRequest).where(
                    QuoteRequest.supply_listing_id == supply_listing_id,
                    QuoteRequest.demand_listing_id == demand_listing_id,
                    QuoteRequest.organisation_id == buyer_org_id,
                    QuoteRequest.seller_organisation_id == seller_organisation_id,
                    QuoteRequest.status.in_(["DRAFT", "SUBMITTED"]),
                )
            )
            .scalars()
            .first()
        )
        if open_request is not None:
            return open_request

        quote_request = QuoteRequest(
            organisation_id=buyer_org_id,
            seller_organisation_id=seller_organisation_id,
            supply_listing_id=supply_listing_id,
            demand_listing_id=demand_listing_id,
            match_result_id=match_result_id,
            match_decision_id=match_decision_id,
            requested_quantity=requested_quantity,
            quantity_unit=demand_listing.quantity_unit,
            target_price=target_price,
            currency=currency,
            delivery_terms=delivery_terms,
            requested_delivery_date=requested_delivery_date,
            additional_requirements=additional_requirements,
            expiry_date=expiry_date,
            status=QuoteRequestStatus.DRAFT.value,
        )
        self._quotes.add(quote_request)
        record_audit_event(
            self._session,
            organisation_id=buyer_org_id,
            actor_user_id=actor_user.id,
            action="quote_request.created",
            entity_type="quote_request",
            entity_id=quote_request.id,
            metadata={
                "seller_organisation_id": str(seller_organisation_id),
                "supply_listing_id": str(supply_listing_id),
                "demand_listing_id": str(demand_listing_id),
                "requested_quantity": str(requested_quantity),
            },
        )
        self._session.commit()
        self._session.refresh(quote_request)
        return quote_request

    def submit_quote_request(
        self,
        actor_user: User,
        quote_request_id: UUID,
    ) -> QuoteRequest:
        quote_request = self._quotes.get_by_id(quote_request_id)
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if quote_request.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only submit quote requests from your organisation.",
            )
        from_status = QuoteRequestStatus(quote_request.status)
        if not is_allowed_quote_request_transition(
            from_status, QuoteRequestStatus.SUBMITTED
        ):
            raise ValidationError(
                "invalid_transition",
                f"Cannot submit quote request in status {from_status.value}.",
            )

        supply_listing = self._session.get(
            SupplyListing, quote_request.supply_listing_id
        )
        if (
            supply_listing is None
            or supply_listing.status != ListingStatus.PUBLISHED.value
        ):
            raise ValidationError(
                "supply_listing_not_published",
                "The supply listing is no longer published.",
            )

        quote_request.status = QuoteRequestStatus.SUBMITTED.value
        quote_request.submitted_at = datetime.now(UTC)
        quote_request.version = (quote_request.version or 0) + 1
        self._quotes.save(quote_request)
        record_audit_event(
            self._session,
            organisation_id=quote_request.organisation_id,
            actor_user_id=actor_user.id,
            action=quote_request_transition_action(
                from_status, QuoteRequestStatus.SUBMITTED
            ),
            entity_type="quote_request",
            entity_id=quote_request.id,
            metadata={
                "from_status": from_status.value,
                "to_status": QuoteRequestStatus.SUBMITTED.value,
            },
        )
        self._notification_service.publish_event(
            organisation_id=quote_request.seller_organisation_id,
            actor_user_id=actor_user.id,
            actor_organisation_id=actor_user.organisation_id,
            type="QUOTE_RECEIVED",
            entity_type="quote_request",
            entity_id=quote_request.id,
            payload={
                "quote_request_id": str(quote_request.id),
                "buyer_organisation_id": str(quote_request.organisation_id),
                "supply_listing_id": str(quote_request.supply_listing_id),
                "demand_listing_id": str(quote_request.demand_listing_id),
                "requested_quantity": str(quote_request.requested_quantity),
                "expiry_date": quote_request.expiry_date.isoformat(),
            },
        )
        self._session.commit()
        self._session.refresh(quote_request)
        return quote_request

    def cancel_quote_request(
        self,
        actor_user: User,
        quote_request_id: UUID,
        reason: str | None = None,
    ) -> QuoteRequest:
        quote_request = self._quotes.get_by_id(quote_request_id)
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if quote_request.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only cancel quote requests from your organisation.",
            )
        from_status = QuoteRequestStatus(quote_request.status)
        if not is_allowed_quote_request_transition(
            from_status, QuoteRequestStatus.CANCELLED
        ):
            raise ValidationError(
                "invalid_transition",
                f"Cannot cancel quote request in status {from_status.value}.",
            )

        quote_request.status = QuoteRequestStatus.CANCELLED.value
        quote_request.version = (quote_request.version or 0) + 1
        self._quotes.save(quote_request)
        record_audit_event(
            self._session,
            organisation_id=quote_request.organisation_id,
            actor_user_id=actor_user.id,
            action=quote_request_transition_action(
                from_status, QuoteRequestStatus.CANCELLED
            ),
            entity_type="quote_request",
            entity_id=quote_request.id,
            metadata={
                "from_status": from_status.value,
                "to_status": QuoteRequestStatus.CANCELLED.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(quote_request)
        return quote_request

    def expire_quote_requests(self) -> list[QuoteRequest]:
        """Systemic: expire SUBMITTED quote requests past their expiry."""
        now = datetime.now(UTC)
        expired = list(
            self._session.execute(
                select(QuoteRequest).where(
                    QuoteRequest.status == QuoteRequestStatus.SUBMITTED.value,
                    QuoteRequest.expiry_date <= now,
                )
            )
            .scalars()
            .all()
        )
        for quote_request in expired:
            from_status = QuoteRequestStatus(quote_request.status)
            quote_request.status = QuoteRequestStatus.EXPIRED.value
            quote_request.version = (quote_request.version or 0) + 1
            self._quotes.save(quote_request)
            record_audit_event(
                self._session,
                organisation_id=quote_request.organisation_id,
                actor_user_id=None,
                action=quote_request_transition_action(
                    from_status, QuoteRequestStatus.EXPIRED
                ),
                entity_type="quote_request",
                entity_id=quote_request.id,
                metadata={"expired_at": now.isoformat()},
            )
        if expired:
            self._session.commit()
        return expired

    def get_quote_request(
        self, actor_user: User, quote_request_id: UUID
    ) -> QuoteRequest:
        quote_request = self._quotes.get_with_relations(quote_request_id)
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if actor_user.organisation_id not in (
            quote_request.organisation_id,
            quote_request.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view quote requests for your organisation.",
            )
        return quote_request

    def list_for_buyer(
        self,
        actor_user: User,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        return self._quotes.list_for_buyer(
            actor_user.organisation_id,
            status=status,
            page=page,
            page_size=page_size,
        )

    def list_for_seller(
        self,
        actor_user: User,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        return self._quotes.list_for_seller(
            actor_user.organisation_id,
            status=status,
            page=page,
            page_size=page_size,
        )

    # -- offers --

    def create_offer(
        self,
        actor_user: User,
        quote_request_id: UUID,
        *,
        material_price: Decimal,
        quantity: Decimal,
        unit: str,
        freight: Decimal = Decimal(0),
        handling: Decimal = Decimal(0),
        taxes: Decimal = Decimal(0),
        supplier_contribution: Decimal = Decimal(0),
        total_estimated_price: Decimal,
        currency: str = "INR",
        delivery_terms: str | None = None,
        validity_days: int | None = None,
        expires_at=None,
        additional_conditions: str | None = None,
    ) -> OfferRevision:
        quote_request = self._quotes.get_by_id(quote_request_id)
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if quote_request.seller_organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only the seller organisation can make offers on this quote request.",
            )
        if quote_request.status not in (
            QuoteRequestStatus.DRAFT.value,
            QuoteRequestStatus.SUBMITTED.value,
        ):
            raise ValidationError(
                "quote_request_not_open",
                "Offers can only be made on open quote requests.",
            )

        if total_estimated_price != (
            material_price + freight + handling + taxes - supplier_contribution
        ):
            raise ValidationError(
                "price_breakdown_inconsistent",
                "total_estimated_price must equal material_price + freight + handling + taxes - supplier_contribution",
            )

        current = self._offers.get_current_submitted(quote_request_id)
        revision_number = (current.revision_number + 1) if current else 1

        offer = OfferRevision(
            quote_request_id=quote_request_id,
            organisation_id=actor_user.organisation_id,
            revision_number=revision_number,
            status=OfferStatus.DRAFT.value,
            material_price=material_price,
            quantity=quantity,
            unit=unit,
            freight=freight,
            handling=handling,
            taxes=taxes,
            supplier_contribution=supplier_contribution,
            total_estimated_price=total_estimated_price,
            currency=currency,
            delivery_terms=delivery_terms,
            validity_days=validity_days,
            expires_at=expires_at,
            additional_conditions=additional_conditions,
        )
        self._offers.add(offer)
        record_audit_event(
            self._session,
            organisation_id=actor_user.organisation_id,
            actor_user_id=actor_user.id,
            action="offer.created",
            entity_type="offer",
            entity_id=offer.id,
            metadata={
                "quote_request_id": str(quote_request_id),
                "revision_number": revision_number,
                "total_estimated_price": str(total_estimated_price),
                "currency": currency,
            },
        )
        self._session.commit()
        self._session.refresh(offer)
        return offer

    def submit_offer(
        self,
        actor_user: User,
        offer_id: UUID,
    ) -> OfferRevision:
        offer = self._offers.lock_for_update(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        if offer.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only submit offers from your organisation.",
            )
        from_status = OfferStatus(offer.status)
        if not is_allowed_offer_transition(from_status, OfferStatus.SUBMITTED):
            raise ValidationError(
                "invalid_transition",
                f"Cannot submit offer in status {from_status.value}.",
            )
        quote_request = offer.quote_request
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if quote_request.status != QuoteRequestStatus.SUBMITTED.value:
            raise ValidationError(
                "quote_request_not_open",
                "Offers can only be submitted on open quote requests.",
            )
        now = datetime.now(UTC)
        if offer.expires_at is not None and offer.expires_at <= now:
            raise ValidationError(
                "offer_already_expired", "The offer expiry is already in the past."
            )

        # A quote request has at most one SUBMITTED revision; supersede it.
        if offer.revision_number > 1:
            previous = self._offers.get_current_submitted(quote_request.id)
            if previous is not None and previous.id != offer.id:
                previous.status = OfferStatus.SUPERSEDED.value
                self._offers.save(previous)

        offer.status = OfferStatus.SUBMITTED.value
        offer.submitted_at = now
        offer.submitted_by_user_id = actor_user.id
        offer.version = (offer.version or 0) + 1
        self._offers.save(offer)
        record_audit_event(
            self._session,
            organisation_id=offer.organisation_id,
            actor_user_id=actor_user.id,
            action=offer_transition_action(from_status, OfferStatus.SUBMITTED),
            entity_type="offer",
            entity_id=offer.id,
            metadata={
                "quote_request_id": str(quote_request.id),
                "revision_number": offer.revision_number,
                "from_status": from_status.value,
                "to_status": OfferStatus.SUBMITTED.value,
            },
        )
        self._notification_service.publish_event(
            organisation_id=quote_request.organisation_id,
            actor_user_id=actor_user.id,
            actor_organisation_id=actor_user.organisation_id,
            type="OFFER_SUBMITTED",
            entity_type="offer",
            entity_id=offer.id,
            payload={
                "offer_id": str(offer.id),
                "quote_request_id": str(quote_request.id),
                "revision_number": offer.revision_number,
                "seller_organisation_id": str(offer.organisation_id),
                "total_estimated_price": str(offer.total_estimated_price),
                "currency": offer.currency,
            },
        )
        self._session.commit()
        self._session.refresh(offer)
        return offer

    def counteroffer_offer(
        self,
        actor_user: User,
        offer_id: UUID,
        *,
        material_price: Decimal | None = None,
        quantity: Decimal | None = None,
        unit: str | None = None,
        freight: Decimal | None = None,
        handling: Decimal | None = None,
        taxes: Decimal | None = None,
        supplier_contribution: Decimal | None = None,
        total_estimated_price: Decimal | None = None,
        currency: str | None = None,
        delivery_terms: str | None = None,
        validity_days: int | None = None,
        expires_at=None,
        additional_conditions: str | None = None,
    ) -> OfferRevision:
        """Seller issues revised terms: a new SUBMITTED revision supersedes the
        current one; previous negotiation terms are never overwritten."""
        offer = self._offers.lock_for_update(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        if offer.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only the issuing organisation can revise this offer.",
            )
        if offer.status_enum != OfferStatus.SUBMITTED:
            raise ValidationError(
                "offer_not_submitted",
                "Only a submitted offer can be counteroffered.",
            )
        quote_request = offer.quote_request
        if (
            quote_request is None
            or quote_request.status != QuoteRequestStatus.SUBMITTED.value
        ):
            raise ValidationError(
                "quote_request_not_open",
                "The quote request is no longer open.",
            )

        new_total = (
            total_estimated_price
            if total_estimated_price is not None
            else (
                (material_price if material_price is not None else offer.material_price)
                + (freight if freight is not None else offer.freight)
                + (handling if handling is not None else offer.handling)
                + (taxes if taxes is not None else offer.taxes)
                - (
                    supplier_contribution
                    if supplier_contribution is not None
                    else offer.supplier_contribution
                )
            )
        )
        new_material_price = (
            offer.material_price if material_price is None else material_price
        )
        new_quantity = offer.quantity if quantity is None else quantity
        new_unit = offer.unit if unit is None else unit
        new_freight = offer.freight if freight is None else freight
        new_handling = offer.handling if handling is None else handling
        new_taxes = offer.taxes if taxes is None else taxes
        new_contribution = (
            offer.supplier_contribution
            if supplier_contribution is None
            else supplier_contribution
        )
        new_currency = offer.currency if currency is None else currency

        if new_total != (
            new_material_price
            + new_freight
            + new_handling
            + new_taxes
            - new_contribution
        ):
            raise ValidationError(
                "price_breakdown_inconsistent",
                "total_estimated_price must equal material_price + freight + handling + taxes - supplier_contribution",
            )

        offer.status = OfferStatus.SUPERSEDED.value
        self._offers.save(offer)

        revision_number = offer.revision_number + 1
        new_offer = OfferRevision(
            quote_request_id=quote_request.id,
            organisation_id=actor_user.organisation_id,
            revision_number=revision_number,
            supersedes_revision_id=offer.id,
            status=OfferStatus.SUBMITTED.value,
            material_price=new_material_price,
            quantity=new_quantity,
            unit=new_unit,
            freight=new_freight,
            handling=new_handling,
            taxes=new_taxes,
            supplier_contribution=new_contribution,
            total_estimated_price=new_total,
            currency=new_currency,
            delivery_terms=(
                offer.delivery_terms if delivery_terms is None else delivery_terms
            ),
            validity_days=(
                offer.validity_days if validity_days is None else validity_days
            ),
            expires_at=offer.expires_at if expires_at is None else expires_at,
            additional_conditions=(
                offer.additional_conditions
                if additional_conditions is None
                else additional_conditions
            ),
            submitted_at=datetime.now(UTC),
            submitted_by_user_id=actor_user.id,
        )
        self._offers.add(new_offer)
        record_audit_event(
            self._session,
            organisation_id=offer.organisation_id,
            actor_user_id=actor_user.id,
            action=offer_transition_action(
                OfferStatus.SUBMITTED, OfferStatus.SUPERSEDED
            ),
            entity_type="offer",
            entity_id=offer.id,
            metadata={
                "from_status": OfferStatus.SUBMITTED.value,
                "to_status": OfferStatus.SUPERSEDED.value,
                "superseded_by_revision": revision_number,
            },
        )
        record_audit_event(
            self._session,
            organisation_id=offer.organisation_id,
            actor_user_id=actor_user.id,
            action=offer_transition_action(OfferStatus.DRAFT, OfferStatus.SUBMITTED),
            entity_type="offer",
            entity_id=new_offer.id,
            metadata={
                "from_status": OfferStatus.DRAFT.value,
                "to_status": OfferStatus.SUBMITTED.value,
                "counteroffer_of_revision": offer.revision_number,
            },
        )
        self._notification_service.publish_event(
            organisation_id=quote_request.organisation_id,
            actor_user_id=actor_user.id,
            actor_organisation_id=actor_user.organisation_id,
            type="COUNTEROFFER_RECEIVED",
            entity_type="offer",
            entity_id=new_offer.id,
            payload={
                "offer_id": str(new_offer.id),
                "quote_request_id": str(quote_request.id),
                "revision_number": revision_number,
                "superseded_revision": offer.revision_number,
                "seller_organisation_id": str(offer.organisation_id),
                "total_estimated_price": str(new_total),
                "currency": new_currency,
            },
        )
        self._session.commit()
        self._session.refresh(new_offer)
        return new_offer

    def accept_offer(
        self,
        actor_user: User,
        offer_id: UUID,
        idempotency_key: str | None = None,
    ) -> Order:
        """Accept a submitted offer: creates exactly one order (idempotent)."""
        offer = self._offers.lock_for_update(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        quote_request = offer.quote_request
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if quote_request.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only the buyer organisation can accept this offer.",
            )

        # A duplicate acceptance returns the existing order before status and
        # expiry checks (the first acceptance moves the offer to ACCEPTED).
        existing = self._orders.get_by_offer_id(offer.id)
        if existing is not None:
            self._session.refresh(existing)
            return existing

        # Status, quote validity and expiry validation live in OrderService so
        # acceptance and order creation share one atomic, idempotent path.
        order = self._order_service.create_order_from_offer(
            actor_user=actor_user,
            offer_id=offer.id,
            idempotency_key=idempotency_key,
        )
        self._session.commit()
        self._session.refresh(order)
        return order

    def reject_offer(
        self,
        actor_user: User,
        offer_id: UUID,
        reason: str | None = None,
    ) -> OfferRevision:
        offer = self._offers.lock_for_update(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        quote_request = offer.quote_request
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if quote_request.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "Only the buyer organisation can reject this offer.",
            )
        from_status = OfferStatus(offer.status)
        if not is_allowed_offer_transition(from_status, OfferStatus.REJECTED):
            raise ValidationError(
                "invalid_transition",
                f"Cannot reject offer in status {from_status.value}.",
            )

        offer.status = OfferStatus.REJECTED.value
        offer.version = (offer.version or 0) + 1
        self._offers.save(offer)
        record_audit_event(
            self._session,
            organisation_id=offer.organisation_id,
            actor_user_id=actor_user.id,
            action=offer_transition_action(from_status, OfferStatus.REJECTED),
            entity_type="offer",
            entity_id=offer.id,
            metadata={
                "quote_request_id": str(quote_request.id),
                "from_status": from_status.value,
                "to_status": OfferStatus.REJECTED.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(offer)
        return offer

    def withdraw_offer(
        self,
        actor_user: User,
        offer_id: UUID,
        reason: str | None = None,
    ) -> OfferRevision:
        offer = self._offers.lock_for_update(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        if offer.organisation_id != actor_user.organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only withdraw offers from your organisation.",
            )
        from_status = OfferStatus(offer.status)
        if not is_allowed_offer_transition(from_status, OfferStatus.WITHDRAWN):
            raise ValidationError(
                "invalid_transition",
                f"Cannot withdraw offer in status {from_status.value}.",
            )

        offer.status = OfferStatus.WITHDRAWN.value
        offer.version = (offer.version or 0) + 1
        self._offers.save(offer)
        record_audit_event(
            self._session,
            organisation_id=offer.organisation_id,
            actor_user_id=actor_user.id,
            action=offer_transition_action(from_status, OfferStatus.WITHDRAWN),
            entity_type="offer",
            entity_id=offer.id,
            metadata={
                "quote_request_id": str(offer.quote_request_id),
                "from_status": from_status.value,
                "to_status": OfferStatus.WITHDRAWN.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(offer)
        return offer

    def expire_offers(self) -> list[OfferRevision]:
        """Systemic: expire SUBMITTED offers past their expiry."""
        now = datetime.now(UTC)
        expired = list(
            self._session.execute(
                select(OfferRevision).where(
                    OfferRevision.status == OfferStatus.SUBMITTED.value,
                    OfferRevision.expires_at.is_not(None),
                    OfferRevision.expires_at <= now,
                )
            )
            .scalars()
            .all()
        )
        for offer in expired:
            from_status = OfferStatus(offer.status)
            offer.status = OfferStatus.EXPIRED.value
            offer.version = (offer.version or 0) + 1
            self._offers.save(offer)
            record_audit_event(
                self._session,
                organisation_id=offer.organisation_id,
                actor_user_id=None,
                action=offer_transition_action(from_status, OfferStatus.EXPIRED),
                entity_type="offer",
                entity_id=offer.id,
                metadata={"expired_at": now.isoformat()},
            )
            self._notification_service.publish_event(
                organisation_id=offer.quote_request.organisation_id,
                actor_user_id=None,
                actor_organisation_id=offer.organisation_id,
                type="OFFER_EXPIRED",
                entity_type="offer",
                entity_id=offer.id,
                payload={
                    "offer_id": str(offer.id),
                    "quote_request_id": str(offer.quote_request_id),
                    "revision_number": offer.revision_number,
                },
            )
            self._notification_service.publish_event(
                organisation_id=offer.organisation_id,
                actor_user_id=None,
                actor_organisation_id=offer.organisation_id,
                type="OFFER_EXPIRED",
                entity_type="offer",
                entity_id=offer.id,
                payload={
                    "offer_id": str(offer.id),
                    "quote_request_id": str(offer.quote_request_id),
                    "revision_number": offer.revision_number,
                },
            )
        if expired:
            self._session.commit()
        return expired

    def get_offer(self, actor_user: User, offer_id: UUID) -> OfferRevision:
        offer = self._offers.get_with_relations(offer_id)
        if offer is None:
            raise NotFoundError("offer_not_found", "Offer not found.")
        if actor_user.organisation_id not in (
            offer.organisation_id,
            offer.quote_request.organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view offers for your organisation.",
            )
        return offer

    def list_offers_for_quote_request(
        self,
        actor_user: User,
        quote_request_id: UUID,
    ) -> list[OfferRevision]:
        quote_request = self._quotes.get_by_id(quote_request_id)
        if quote_request is None:
            raise NotFoundError("quote_request_not_found", "Quote request not found.")
        if actor_user.organisation_id not in (
            quote_request.organisation_id,
            quote_request.seller_organisation_id,
        ):
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view offers for your organisation.",
            )
        return self._offers.list_for_quote_request(quote_request_id)

    def list_offers_for_organisation(
        self,
        actor_user: User,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        return self._offers.list_for_organisation(
            actor_user.organisation_id,
            status=status,
            page=page,
            page_size=page_size,
        )


__all__ = ["QuoteRequestService"]
