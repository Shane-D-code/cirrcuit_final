"""Phase 3: Industrial exchange listing API endpoints.

Endpoints for supply and demand listings with full lifecycle management,
public/restricted privacy separation, and audit.

Every listing mutation is audited. Restricted fields are only returned to the
listing's owning organisation.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import (
    CurrentUser,
    DemandListingServiceDep,
    SupplyListingServiceDep,
)
from app.core.exceptions import NotFoundError
from app.schemas.listing import (
    DemandListingClose,
    DemandListingCreate,
    DemandListingPause,
    DemandListingPublic,
    DemandListingReject,
    DemandListingRestricted,
    DemandListingUpdate,
    ListingListParams,
    ListingListResponse,
    SupplyListingClose,
    SupplyListingCreate,
    SupplyListingPause,
    SupplyListingPublic,
    SupplyListingReject,
    SupplyListingRestricted,
    SupplyListingUpdate,
)

router = APIRouter(prefix="/listings", tags=["listings"])


# ---------------------------------------------------------------------------
# Supply listings - public (cross-organisation, published only)
# ---------------------------------------------------------------------------


@router.get(
    "/supply/public",
    response_model=ListingListResponse,
    summary="List published supply listings (public view)",
)
def list_public_supply_listings(
    service: SupplyListingServiceDep,
    material_concept_id: UUID | None = None,
    status: str | None = None,
    location: str | None = None,
    availability_date_from: date | None = None,
    availability_date_to: date | None = None,
    min_quantity: Decimal | None = None,
    max_quantity: Decimal | None = None,
    quantity_unit: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> ListingListResponse:
    params = ListingListParams(
        material_concept_id=material_concept_id,
        status=status,  # type: ignore[arg-type]
        location=location,
        availability_date_from=availability_date_from,
        availability_date_to=availability_date_to,
        min_quantity=min_quantity,
        max_quantity=max_quantity,
        quantity_unit=quantity_unit,
        page=page,
        page_size=page_size,
    )
    items, total = service.list_public(
        material_concept_id=params.material_concept_id,
        status=params.status,
        location=params.location,
        availability_date_from=params.availability_date_from,
        availability_date_to=params.availability_date_to,
        min_quantity=params.min_quantity,
        max_quantity=params.max_quantity,
        quantity_unit=params.quantity_unit,
        page=params.page,
        page_size=params.page_size,
    )
    pages = (total + params.page_size - 1) // params.page_size
    return ListingListResponse(
        items=[SupplyListingPublic.model_validate(i) for i in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
        pages=pages,
    )


@router.get(
    "/supply/public/{listing_id}",
    response_model=SupplyListingPublic,
    summary="Get a public supply listing by ID",
)
def get_public_supply_listing(
    listing_id: UUID,
    service: SupplyListingServiceDep,
) -> SupplyListingPublic:
    listing = service._listings.get_by_id(listing_id)  # type: ignore[attr-defined]
    if listing is None:
        raise NotFoundError("listing_not_found", "Supply listing not found.")
    if listing.status != "PUBLISHED":
        raise NotFoundError("listing_not_found", "Supply listing not found.")
    return SupplyListingPublic.model_validate(listing)


# ---------------------------------------------------------------------------
# Supply listings - owning organisation (restricted fields)
# ---------------------------------------------------------------------------


@router.get(
    "/supply",
    response_model=list[SupplyListingRestricted],
    summary="List supply listings for the caller's organisation",
)
def list_my_supply_listings(
    actor: CurrentUser,
    service: SupplyListingServiceDep,
    material_concept_id: UUID | None = None,
    status: str | None = None,
    location: str | None = None,
    availability_date_from: date | None = None,
    availability_date_to: date | None = None,
    min_quantity: Decimal | None = None,
    max_quantity: Decimal | None = None,
    quantity_unit: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> list[SupplyListingRestricted]:
    items, _total = service.list_for_organisation(
        actor_organisation_id=actor.organisation_id,
        material_concept_id=material_concept_id,
        status=status,
        location=location,
        availability_date_from=availability_date_from,
        availability_date_to=availability_date_to,
        min_quantity=min_quantity,
        max_quantity=max_quantity,
        quantity_unit=quantity_unit,
        page=page,
        page_size=page_size,
    )
    return [SupplyListingRestricted.model_validate(i) for i in items]


@router.get(
    "/supply/{listing_id}",
    response_model=SupplyListingRestricted,
    summary="Get a supply listing by ID (owning organisation)",
)
def get_my_supply_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.get_for_organisation(actor.organisation_id, listing_id)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply",
    response_model=SupplyListingRestricted,
    status_code=status.HTTP_201_CREATED,
    summary="Create a supply listing (DRAFT)",
)
def create_supply_listing(
    payload: SupplyListingCreate,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.create_supply_listing(actor.organisation_id, payload)
    return SupplyListingRestricted.model_validate(listing)


@router.patch(
    "/supply/{listing_id}",
    response_model=SupplyListingRestricted,
    summary="Update a supply listing (DRAFT or REJECTED only)",
)
def update_supply_listing(
    listing_id: UUID,
    payload: SupplyListingUpdate,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.update_supply_listing(actor.organisation_id, listing_id, payload)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/submit",
    response_model=SupplyListingRestricted,
    summary="Submit a DRAFT listing for review (DRAFT -> PENDING_REVIEW)",
)
def submit_supply_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.submit_for_review(actor.organisation_id, listing_id)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/publish",
    response_model=SupplyListingRestricted,
    summary="Publish a reviewed listing (PENDING_REVIEW -> PUBLISHED)",
)
def publish_supply_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.publish(actor.organisation_id, listing_id)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/pause",
    response_model=SupplyListingRestricted,
    summary="Pause a published listing",
)
def pause_supply_listing(
    listing_id: UUID,
    payload: SupplyListingPause,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.pause(actor.organisation_id, listing_id, reason=payload.reason)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/resume",
    response_model=SupplyListingRestricted,
    summary="Resume a paused listing (PAUSED -> PUBLISHED)",
)
def resume_supply_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.resume(actor.organisation_id, listing_id)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/close",
    response_model=SupplyListingRestricted,
    summary="Close a listing",
)
def close_supply_listing(
    listing_id: UUID,
    payload: SupplyListingClose,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.close(actor.organisation_id, listing_id, reason=payload.reason)
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/reject",
    response_model=SupplyListingRestricted,
    summary="Reject a PENDING_REVIEW listing (reviewer)",
)
def reject_supply_listing(
    listing_id: UUID,
    payload: SupplyListingReject,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.reject(
        actor.organisation_id, listing_id, rejection_reason=payload.rejection_reason
    )
    return SupplyListingRestricted.model_validate(listing)


@router.post(
    "/supply/{listing_id}/resubmit",
    response_model=SupplyListingRestricted,
    summary="Resubmit a REJECTED listing as DRAFT",
)
def resubmit_supply_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: SupplyListingServiceDep,
) -> SupplyListingRestricted:
    listing = service.resubmit(actor.organisation_id, listing_id)
    return SupplyListingRestricted.model_validate(listing)


# ---------------------------------------------------------------------------
# Demand listings - public (cross-organisation, published only)
# ---------------------------------------------------------------------------


@router.get(
    "/demand/public",
    response_model=ListingListResponse,
    summary="List published demand listings (public view)",
)
def list_public_demand_listings(
    service: DemandListingServiceDep,
    material_concept_id: UUID | None = None,
    status: str | None = None,
    location: str | None = None,
    target_delivery_date_from: date | None = None,
    target_delivery_date_to: date | None = None,
    min_quantity: Decimal | None = None,
    max_quantity: Decimal | None = None,
    quantity_unit: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> ListingListResponse:
    items, total = service.list_public(
        material_concept_id=material_concept_id,
        status=status,
        location=location,
        target_delivery_date_from=target_delivery_date_from,
        target_delivery_date_to=target_delivery_date_to,
        min_quantity=min_quantity,
        max_quantity=max_quantity,
        quantity_unit=quantity_unit,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size
    return ListingListResponse(
        items=[DemandListingPublic.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get(
    "/demand/public/{listing_id}",
    response_model=DemandListingPublic,
    summary="Get a public demand listing by ID",
)
def get_public_demand_listing(
    listing_id: UUID,
    service: DemandListingServiceDep,
) -> DemandListingPublic:
    listing = service._listings.get_by_id(listing_id)  # type: ignore[attr-defined]
    if listing is None:
        raise NotFoundError("listing_not_found", "Demand listing not found.")
    if listing.status != "PUBLISHED":
        raise NotFoundError("listing_not_found", "Demand listing not found.")
    return DemandListingPublic.model_validate(listing)


# ---------------------------------------------------------------------------
# Demand listings - owning organisation (restricted fields)
# ---------------------------------------------------------------------------


@router.get(
    "/demand",
    response_model=list[DemandListingRestricted],
    summary="List demand listings for the caller's organisation",
)
def list_my_demand_listings(
    actor: CurrentUser,
    service: DemandListingServiceDep,
    material_concept_id: UUID | None = None,
    status: str | None = None,
    location: str | None = None,
    target_delivery_date_from: date | None = None,
    target_delivery_date_to: date | None = None,
    min_quantity: Decimal | None = None,
    max_quantity: Decimal | None = None,
    quantity_unit: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> list[DemandListingRestricted]:
    items, _total = service.list_for_organisation(
        actor_organisation_id=actor.organisation_id,
        material_concept_id=material_concept_id,
        status=status,
        location=location,
        target_delivery_date_from=target_delivery_date_from,
        target_delivery_date_to=target_delivery_date_to,
        min_quantity=min_quantity,
        max_quantity=max_quantity,
        quantity_unit=quantity_unit,
        page=page,
        page_size=page_size,
    )
    return [DemandListingRestricted.model_validate(i) for i in items]


@router.get(
    "/demand/{listing_id}",
    response_model=DemandListingRestricted,
    summary="Get a demand listing by ID (owning organisation)",
)
def get_my_demand_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.get_for_organisation(actor.organisation_id, listing_id)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand",
    response_model=DemandListingRestricted,
    status_code=status.HTTP_201_CREATED,
    summary="Create a demand listing (DRAFT)",
)
def create_demand_listing(
    payload: DemandListingCreate,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.create_demand_listing(actor.organisation_id, payload)
    return DemandListingRestricted.model_validate(listing)


@router.patch(
    "/demand/{listing_id}",
    response_model=DemandListingRestricted,
    summary="Update a demand listing (DRAFT or REJECTED only)",
)
def update_demand_listing(
    listing_id: UUID,
    payload: DemandListingUpdate,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.update_demand_listing(actor.organisation_id, listing_id, payload)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/submit",
    response_model=DemandListingRestricted,
    summary="Submit a DRAFT demand listing for review",
)
def submit_demand_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.submit_for_review(actor.organisation_id, listing_id)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/publish",
    response_model=DemandListingRestricted,
    summary="Publish a reviewed demand listing",
)
def publish_demand_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.publish(actor.organisation_id, listing_id)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/pause",
    response_model=DemandListingRestricted,
    summary="Pause a published demand listing",
)
def pause_demand_listing(
    listing_id: UUID,
    payload: DemandListingPause,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.pause(actor.organisation_id, listing_id, reason=payload.reason)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/resume",
    response_model=DemandListingRestricted,
    summary="Resume a paused demand listing",
)
def resume_demand_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.resume(actor.organisation_id, listing_id)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/close",
    response_model=DemandListingRestricted,
    summary="Close a demand listing",
)
def close_demand_listing(
    listing_id: UUID,
    payload: DemandListingClose,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.close(actor.organisation_id, listing_id, reason=payload.reason)
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/reject",
    response_model=DemandListingRestricted,
    summary="Reject a PENDING_REVIEW demand listing",
)
def reject_demand_listing(
    listing_id: UUID,
    payload: DemandListingReject,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.reject(
        actor.organisation_id, listing_id, rejection_reason=payload.rejection_reason
    )
    return DemandListingRestricted.model_validate(listing)


@router.post(
    "/demand/{listing_id}/resubmit",
    response_model=DemandListingRestricted,
    summary="Resubmit a REJECTED demand listing as DRAFT",
)
def resubmit_demand_listing(
    listing_id: UUID,
    actor: CurrentUser,
    service: DemandListingServiceDep,
) -> DemandListingRestricted:
    listing = service.resubmit(actor.organisation_id, listing_id)
    return DemandListingRestricted.model_validate(listing)


__all__ = ["router"]
