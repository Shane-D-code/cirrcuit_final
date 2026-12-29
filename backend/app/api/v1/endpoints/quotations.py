"""Phase 5: Quotation, negotiation and order API.

Endpoints:
  POST/GET       /quotes                  quote requests (buyer side)
  GET            /quotes/inbox            quote requests received (seller side)
  POST           /quotes/{id}/submit      submit a draft quote request
  POST           /quotes/{id}/cancel      cancel a quote request
  POST           /quotes/{id}/offers      create an offer revision (seller)
  GET            /quotes/{id}/offers      list offer revisions
  POST           /quotes/{id}/offers/{offer_id}/submit
  POST           /quotes/{id}/offers/{offer_id}/accept   -> creates an order
  POST           /quotes/{id}/offers/{offer_id}/reject
  POST           /quotes/{id}/offers/{offer_id}/withdraw
  POST           /quotes/{id}/offers/{offer_id}/counteroffer

  GET            /orders                  orders for the caller's organisation
  GET            /orders/{id}             order details with frozen terms
  POST           /orders/{id}/transition  order lifecycle transition
  GET            /orders/{id}/history     order status history

  GET            /notifications           notification events for the caller's org
  POST           /notifications/deliver   deliver pending notification events
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.models.quotations import OrderStatus, QuoteRequestStatus
from app.schemas.quotations import (
    ListResponse,
    NotificationEventRead,
    OfferAccept,
    OfferCounteroffer,
    OfferReject,
    OfferRevisionCreate,
    OfferRevisionPublic,
    OfferSubmit,
    OfferWithdraw,
    OrderPublic,
    OrderTransition,
    QuoteRequestCancel,
    QuoteRequestCreate,
    QuoteRequestPublic,
    QuoteRequestSubmit,
)
from app.services.notification_service import NotificationService
from app.services.order_service import OrderService
from app.services.quotation_service import QuoteRequestService

quotes_router = APIRouter(prefix="/quotes", tags=["quotes"])
orders_router = APIRouter(prefix="/orders", tags=["orders"])
notifications_router = APIRouter(prefix="/notifications", tags=["notifications"])


def _get_quotation_service(session: DbSession) -> QuoteRequestService:
    return QuoteRequestService(session)


def _get_order_service(session: DbSession) -> OrderService:
    return OrderService(session)


def _get_notification_service(session: DbSession) -> NotificationService:
    return NotificationService(session)


QuotationServiceDep = Annotated[QuoteRequestService, Depends(_get_quotation_service)]
OrderServiceDep = Annotated[OrderService, Depends(_get_order_service)]
NotificationServiceDep = Annotated[
    NotificationService, Depends(_get_notification_service)
]


# ---------------------------------------------------------------------------
# Quote requests
# ---------------------------------------------------------------------------


@quotes_router.post(
    "",
    response_model=QuoteRequestPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Request a quotation from an eligible supply listing",
)
def create_quote_request(
    payload: QuoteRequestCreate,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> QuoteRequestPublic:
    quote_request = service.create_quote_request(
        actor_user=actor,
        seller_organisation_id=payload.seller_organisation_id,
        supply_listing_id=payload.supply_listing_id,
        demand_listing_id=payload.demand_listing_id,
        match_result_id=payload.match_result_id,
        match_decision_id=payload.match_decision_id,
        requested_quantity=payload.requested_quantity,
        target_price=payload.target_price,
        currency=payload.currency,
        delivery_terms=payload.delivery_terms,
        requested_delivery_date=payload.requested_delivery_date,
        additional_requirements=payload.additional_requirements,
        expiry_date=payload.expiry_date,
    )
    return QuoteRequestPublic.model_validate(quote_request)


@quotes_router.get(
    "",
    response_model=ListResponse,
    summary="List quote requests sent by the caller's organisation",
)
def list_my_quote_requests(
    actor: CurrentUser,
    service: QuotationServiceDep,
    status_filter: QuoteRequestStatus | None = Query(default=None, alias="status"),  # noqa: B008
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ListResponse:
    items, total = service.list_for_buyer(
        actor,
        status=status_filter.value if status_filter else None,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size
    return ListResponse(
        items=[QuoteRequestPublic.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@quotes_router.get(
    "/inbox",
    response_model=ListResponse,
    summary="List quote requests received by the caller's organisation",
)
def list_quote_requests_inbox(
    actor: CurrentUser,
    service: QuotationServiceDep,
    status_filter: QuoteRequestStatus | None = Query(default=None, alias="status"),  # noqa: B008
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ListResponse:
    items, total = service.list_for_seller(
        actor,
        status=status_filter.value if status_filter else None,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size
    return ListResponse(
        items=[QuoteRequestPublic.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@quotes_router.get(
    "/{quote_request_id}",
    response_model=QuoteRequestPublic,
    summary="Get a quote request (party to the request only)",
)
def get_quote_request(
    quote_request_id: UUID,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> QuoteRequestPublic:
    quote_request = service.get_quote_request(actor, quote_request_id)
    return QuoteRequestPublic.model_validate(quote_request)


@quotes_router.post(
    "/{quote_request_id}/submit",
    response_model=QuoteRequestPublic,
    summary="Submit a draft quote request (DRAFT -> SUBMITTED)",
)
def submit_quote_request(
    quote_request_id: UUID,
    actor: CurrentUser,
    service: QuotationServiceDep,
    payload: QuoteRequestSubmit = Body(default=None),  # noqa: B008
) -> QuoteRequestPublic:
    del payload
    quote_request = service.submit_quote_request(actor, quote_request_id)
    return QuoteRequestPublic.model_validate(quote_request)


@quotes_router.post(
    "/{quote_request_id}/cancel",
    response_model=QuoteRequestPublic,
    summary="Cancel a quote request",
)
def cancel_quote_request(
    quote_request_id: UUID,
    payload: QuoteRequestCancel,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> QuoteRequestPublic:
    quote_request = service.cancel_quote_request(
        actor, quote_request_id, reason=payload.reason
    )
    return QuoteRequestPublic.model_validate(quote_request)


# ---------------------------------------------------------------------------
# Offers
# ---------------------------------------------------------------------------


@quotes_router.post(
    "/{quote_request_id}/offers",
    response_model=OfferRevisionPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create an offer revision on a quote request (seller)",
)
def create_offer(
    quote_request_id: UUID,
    payload: OfferRevisionCreate,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> OfferRevisionPublic:
    offer = service.create_offer(
        actor_user=actor,
        quote_request_id=quote_request_id,
        material_price=payload.material_price,
        quantity=payload.quantity,
        unit=payload.unit.value,
        freight=payload.freight,
        handling=payload.handling,
        taxes=payload.taxes,
        supplier_contribution=payload.supplier_contribution,
        total_estimated_price=payload.total_estimated_price,
        currency=payload.currency,
        delivery_terms=payload.delivery_terms,
        validity_days=payload.validity_days,
        expires_at=payload.expires_at,
        additional_conditions=payload.additional_conditions,
    )
    return OfferRevisionPublic.model_validate(offer)


@quotes_router.get(
    "/{quote_request_id}/offers/{offer_id}",
    response_model=OfferRevisionPublic,
    summary="Get a single offer revision",
)
def get_offer(
    quote_request_id: UUID,
    offer_id: UUID,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> OfferRevisionPublic:
    del quote_request_id
    offer = service.get_offer(actor, offer_id)
    return OfferRevisionPublic.model_validate(offer)


@quotes_router.get(
    "/{quote_request_id}/offers",
    response_model=list[OfferRevisionPublic],
    summary="List all offer revisions for a quote request",
)
def list_offers(
    quote_request_id: UUID,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> list[OfferRevisionPublic]:
    offers = service.list_offers_for_quote_request(actor, quote_request_id)
    return [OfferRevisionPublic.model_validate(o) for o in offers]


@quotes_router.post(
    "/{quote_request_id}/offers/{offer_id}/submit",
    response_model=OfferRevisionPublic,
    summary="Submit an offer draft (DRAFT -> SUBMITTED)",
)
def submit_offer(
    quote_request_id: UUID,
    offer_id: UUID,
    actor: CurrentUser,
    service: QuotationServiceDep,
    payload: OfferSubmit = Body(default=None),  # noqa: B008
) -> OfferRevisionPublic:
    del quote_request_id, payload
    offer = service.submit_offer(actor, offer_id)
    return OfferRevisionPublic.model_validate(offer)


@quotes_router.post(
    "/{quote_request_id}/offers/{offer_id}/accept",
    response_model=OrderPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Accept a submitted offer: creates exactly one order",
)
def accept_offer(
    quote_request_id: UUID,
    offer_id: UUID,
    actor: CurrentUser,
    service: QuotationServiceDep,
    payload: OfferAccept = Body(default=None),  # noqa: B008
) -> OrderPublic:
    del quote_request_id
    order = service.accept_offer(
        actor, offer_id, idempotency_key=payload.idempotency_key if payload else None
    )
    return OrderPublic.model_validate(order)


@quotes_router.post(
    "/{quote_request_id}/offers/{offer_id}/reject",
    response_model=OfferRevisionPublic,
    summary="Reject a submitted offer (buyer)",
)
def reject_offer(
    quote_request_id: UUID,
    offer_id: UUID,
    payload: OfferReject,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> OfferRevisionPublic:
    del quote_request_id
    offer = service.reject_offer(actor, offer_id, reason=payload.reason)
    return OfferRevisionPublic.model_validate(offer)


@quotes_router.post(
    "/{quote_request_id}/offers/{offer_id}/withdraw",
    response_model=OfferRevisionPublic,
    summary="Withdraw a submitted offer (seller)",
)
def withdraw_offer(
    quote_request_id: UUID,
    offer_id: UUID,
    payload: OfferWithdraw,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> OfferRevisionPublic:
    del quote_request_id
    offer = service.withdraw_offer(actor, offer_id, reason=payload.reason)
    return OfferRevisionPublic.model_validate(offer)


@quotes_router.post(
    "/{quote_request_id}/offers/{offer_id}/counteroffer",
    response_model=OfferRevisionPublic,
    summary="Issue revised offer terms as a new revision (seller)",
)
def counteroffer_offer(
    quote_request_id: UUID,
    offer_id: UUID,
    payload: OfferCounteroffer,
    actor: CurrentUser,
    service: QuotationServiceDep,
) -> OfferRevisionPublic:
    del quote_request_id
    offer = service.counteroffer_offer(
        actor,
        offer_id,
        material_price=payload.material_price,
        quantity=payload.quantity,
        unit=payload.unit.value if payload.unit else None,
        freight=payload.freight,
        handling=payload.handling,
        taxes=payload.taxes,
        supplier_contribution=payload.supplier_contribution,
        total_estimated_price=payload.total_estimated_price,
        currency=payload.currency,
        delivery_terms=payload.delivery_terms,
        validity_days=payload.validity_days,
        expires_at=payload.expires_at,
        additional_conditions=payload.additional_conditions,
    )
    return OfferRevisionPublic.model_validate(offer)


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------


@orders_router.get(
    "",
    response_model=ListResponse,
    summary="List orders for the caller's organisation",
)
def list_orders(
    actor: CurrentUser,
    service: OrderServiceDep,
    role: str | None = Query(default=None, description="buyer or seller"),
    status_filter: OrderStatus | None = Query(default=None, alias="status"),  # noqa: B008
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ListResponse:
    items, total = service.list_for_organisation(
        actor,
        role=role,
        status=status_filter.value if status_filter else None,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size
    return ListResponse(
        items=[OrderPublic.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@orders_router.get(
    "/{order_id}",
    response_model=OrderPublic,
    summary="Get an order with its frozen commercial terms",
)
def get_order(
    order_id: UUID,
    actor: CurrentUser,
    service: OrderServiceDep,
) -> OrderPublic:
    order = service.get_order(actor, order_id)
    return OrderPublic.model_validate(order)


@orders_router.post(
    "/{order_id}/transition",
    response_model=OrderPublic,
    summary="Transition an order through its lifecycle (authorised actors only)",
)
def transition_order(
    order_id: UUID,
    payload: OrderTransition,
    actor: CurrentUser,
    service: OrderServiceDep,
) -> OrderPublic:
    order = service.transition_order(
        actor_user=actor,
        order_id=order_id,
        to_status=payload.to_status,
        comment=payload.comment,
    )
    return OrderPublic.model_validate(order)


@orders_router.get(
    "/{order_id}/history",
    response_model=list[dict],
    summary="Order status history (audit trail of transitions)",
)
def order_history(
    order_id: UUID,
    actor: CurrentUser,
    service: OrderServiceDep,
) -> list[dict]:
    service.get_order(actor, order_id)  # authorisation check
    history = service.get_order_history(order_id)
    return [
        {
            "id": str(h.id),
            "from_status": h.from_status,
            "to_status": h.to_status,
            "actor_user_id": str(h.actor_user_id) if h.actor_user_id else None,
            "actor_organisation_id": str(h.actor_organisation_id),
            "action": h.action,
            "metadata": h.event_metadata,
            "created_at": h.created_at.isoformat(),
        }
        for h in history
    ]


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------


@notifications_router.get(
    "",
    response_model=ListResponse,
    summary="List notification events for the caller's organisation",
)
def list_notifications(
    actor: CurrentUser,
    service: NotificationServiceDep,
    type: str | None = Query(default=None, alias="type"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ListResponse:
    items, total = service.list_for_organisation(
        actor.organisation_id, type=type, page=page, page_size=page_size
    )
    pages = (total + page_size - 1) // page_size
    return ListResponse(
        items=[NotificationEventRead.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@notifications_router.post(
    "/deliver",
    status_code=status.HTTP_200_OK,
    summary="Deliver pending notification events (retry-safe)",
)
def deliver_notifications(
    actor: CurrentUser,
    service: NotificationServiceDep,
    limit: int = Query(default=100, ge=1, le=1000),
) -> dict[str, int]:
    delivered = service.deliver_pending_events(limit=limit)
    return {"delivered": delivered}


__all__ = ["notifications_router", "orders_router", "quotes_router"]
