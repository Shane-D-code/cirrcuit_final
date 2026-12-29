"""Exchange and industrial workflow policy integration API endpoints (Milestone 8E)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DbSession
from app.modules.policy.services import PolicyExchangeIntegrationService

router = APIRouter(prefix="/policy/exchange", tags=["policy-exchange-integration"])


def _service(session: DbSession) -> PolicyExchangeIntegrationService:
    return PolicyExchangeIntegrationService(session)


# ---- Listing readiness ----


@router.post(
    "/listings/{listing_id}/readiness",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Assess regulatory readiness for a listing before publication",
)
def assess_listing_readiness(
    listing_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> dict:
    service = _service(session)
    listing_type = payload.get("listing_type", "supply")
    context = payload.get("context", {})
    return service.assess_listing_readiness(
        current_user=current_user,
        listing_id=listing_id,
        listing_type=listing_type,
        context=context,
    )


# ---- Match constraints ----


@router.post(
    "/matches/{match_id}/regulatory-constraints",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Assess regulatory constraints for a match result",
)
def assess_match_constraints(
    match_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> dict:
    service = _service(session)
    context = payload.get("context", {})
    return service.assess_match_regulatory_constraints(
        current_user=current_user,
        match_id=match_id,
        context=context,
    )


# ---- Order context ----


@router.post(
    "/orders/{order_id}/regulatory-context",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Connect regulatory assessments to commercial order lifecycle",
)
def assess_order_context(
    order_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> dict:
    service = _service(session)
    context = payload.get("context", {})
    return service.assess_order_regulatory_context(
        current_user=current_user,
        order_id=order_id,
        context=context,
    )


# ---- Fulfilment obligations ----


@router.post(
    "/shipments/{shipment_id}/obligations",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Integrate applicable obligations into fulfilment",
)
def assess_fulfilment_obligations(
    shipment_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> dict:
    service = _service(session)
    context = payload.get("context", {})
    return service.assess_fulfilment_obligations(
        current_user=current_user,
        shipment_id=shipment_id,
        context=context,
    )


# ---- Unified dashboard ----


@router.get(
    "/dashboard",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Unified Policy Intelligence dashboard",
)
def get_unified_dashboard(
    current_user: CurrentUser,
    session: DbSession,
) -> dict:
    service = _service(session)
    return service.get_unified_dashboard(current_user=current_user)
