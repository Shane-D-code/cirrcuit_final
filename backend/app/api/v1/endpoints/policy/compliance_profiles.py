"""Compliance profile API endpoints (organisation and facility)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.modules.policy.schemas.policy_obligation import (
    FacilityComplianceProfileCreate,
    FacilityComplianceProfileRead,
    FacilityComplianceProfileUpdate,
    OrganisationComplianceProfileCreate,
    OrganisationComplianceProfileRead,
    OrganisationComplianceProfileUpdate,
    serialize_facility_profile,
    serialize_org_profile,
)
from app.modules.policy.services import ComplianceProfileService

router = APIRouter(
    prefix="/policy/compliance-profiles", tags=["policy-compliance-profiles"]
)


def _service(session: DbSession) -> ComplianceProfileService:
    return ComplianceProfileService(session)


# ── Organisation profiles ──────────────────────────────────────────────────


@router.post(
    "/organisation",
    response_model=OrganisationComplianceProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an organisation compliance profile",
)
def create_org_profile(
    payload: OrganisationComplianceProfileCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> OrganisationComplianceProfileRead:
    service = _service(session)
    profile = service.create_org_profile(
        current_user=current_user,
        profile_id=payload.profile_id,
        name=payload.name,
        description=payload.description,
        geographic_jurisdiction_id=payload.geographic_jurisdiction_id,
        industrial_activity_ids=payload.industrial_activity_ids,
        material_category_ids=payload.material_category_ids,
        intended_application_ids=payload.intended_application_ids,
        applicable_obligation_ids=payload.applicable_obligation_ids,
    )
    return serialize_org_profile(profile)


@router.get(
    "/organisation",
    response_model=list[OrganisationComplianceProfileRead],
    summary="List organisation compliance profiles",
)
def list_org_profiles(
    current_user: CurrentUser,
    session: DbSession,
    jurisdiction_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[OrganisationComplianceProfileRead]:
    service = _service(session)
    profiles = service.list_org_profiles(
        organisation_id=current_user.organisation_id,
        jurisdiction_id=jurisdiction_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_org_profile(p) for p in profiles]


@router.get(
    "/organisation/{profile_id}",
    response_model=OrganisationComplianceProfileRead,
    summary="Get an organisation compliance profile",
)
def get_org_profile(
    profile_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> OrganisationComplianceProfileRead:
    service = _service(session)
    profile = service.get_org_profile(
        organisation_id=current_user.organisation_id,
        profile_id=profile_id,
    )
    if profile is None:
        raise NotFoundError("profile_not_found", "Compliance profile not found.")
    return serialize_org_profile(profile)


@router.patch(
    "/organisation/{profile_id}",
    response_model=OrganisationComplianceProfileRead,
    summary="Update an organisation compliance profile",
)
def update_org_profile(
    profile_id: UUID,
    payload: OrganisationComplianceProfileUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> OrganisationComplianceProfileRead:
    service = _service(session)
    updates = payload.model_dump(exclude_unset=True)
    profile = service.update_org_profile(
        current_user=current_user,
        profile_id=profile_id,
        updates=updates,
    )
    return serialize_org_profile(profile)


@router.delete(
    "/organisation/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an organisation compliance profile",
)
def delete_org_profile(
    profile_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> None:
    service = _service(session)
    service.delete_org_profile(current_user=current_user, profile_id=profile_id)


@router.post(
    "/organisation/{profile_id}/obligations",
    response_model=OrganisationComplianceProfileRead,
    summary="Link obligations to an organisation compliance profile",
)
def link_org_obligations(
    profile_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> OrganisationComplianceProfileRead:
    service = _service(session)
    obligation_ids = [UUID(oid) for oid in payload.get("obligation_ids", [])]
    profile = service.link_obligations_to_org_profile(
        current_user=current_user,
        profile_id=profile_id,
        obligation_ids=obligation_ids,
    )
    return serialize_org_profile(profile)


# ── Facility profiles ──────────────────────────────────────────────────────


@router.post(
    "/facility",
    response_model=FacilityComplianceProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a facility compliance profile",
)
def create_facility_profile(
    payload: FacilityComplianceProfileCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> FacilityComplianceProfileRead:
    service = _service(session)
    profile = service.create_facility_profile(
        current_user=current_user,
        profile_id=payload.profile_id,
        name=payload.name,
        facility_id=payload.facility_id,
        description=payload.description,
        geographic_jurisdiction_id=payload.geographic_jurisdiction_id,
        industrial_activity_ids=payload.industrial_activity_ids,
        material_category_ids=payload.material_category_ids,
        intended_application_ids=payload.intended_application_ids,
        applicable_obligation_ids=payload.applicable_obligation_ids,
        permits=payload.permits,
        capacity_quantity_attributes=payload.capacity_quantity_attributes,
    )
    return serialize_facility_profile(profile)


@router.get(
    "/facility",
    response_model=list[FacilityComplianceProfileRead],
    summary="List facility compliance profiles",
)
def list_facility_profiles(
    current_user: CurrentUser,
    session: DbSession,
    facility_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[FacilityComplianceProfileRead]:
    service = _service(session)
    profiles = service.list_facility_profiles(
        organisation_id=current_user.organisation_id,
        facility_id=facility_id,
        limit=limit,
        offset=offset,
    )
    return [serialize_facility_profile(p) for p in profiles]


@router.get(
    "/facility/{profile_id}",
    response_model=FacilityComplianceProfileRead,
    summary="Get a facility compliance profile",
)
def get_facility_profile(
    profile_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> FacilityComplianceProfileRead:
    service = _service(session)
    profile = service.get_facility_profile(
        organisation_id=current_user.organisation_id,
        profile_id=profile_id,
    )
    if profile is None:
        raise NotFoundError("profile_not_found", "Compliance profile not found.")
    return serialize_facility_profile(profile)


@router.get(
    "/facility/by-facility/{facility_id}",
    response_model=FacilityComplianceProfileRead,
    summary="Get the compliance profile for a facility",
)
def get_facility_profile_by_facility(
    facility_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> FacilityComplianceProfileRead:
    service = _service(session)
    profile = service.get_facility_profile_by_facility(
        organisation_id=current_user.organisation_id,
        facility_id=facility_id,
    )
    if profile is None:
        raise NotFoundError("profile_not_found", "Compliance profile not found.")
    return serialize_facility_profile(profile)


@router.patch(
    "/facility/{profile_id}",
    response_model=FacilityComplianceProfileRead,
    summary="Update a facility compliance profile",
)
def update_facility_profile(
    profile_id: UUID,
    payload: FacilityComplianceProfileUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> FacilityComplianceProfileRead:
    service = _service(session)
    updates = payload.model_dump(exclude_unset=True)
    profile = service.update_facility_profile(
        current_user=current_user,
        profile_id=profile_id,
        updates=updates,
    )
    return serialize_facility_profile(profile)


@router.delete(
    "/facility/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a facility compliance profile",
)
def delete_facility_profile(
    profile_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> None:
    service = _service(session)
    service.delete_facility_profile(current_user=current_user, profile_id=profile_id)


@router.post(
    "/facility/{profile_id}/obligations",
    response_model=FacilityComplianceProfileRead,
    summary="Link obligations to a facility compliance profile",
)
def link_facility_obligations(
    profile_id: UUID,
    payload: dict[str, Any],
    current_user: CurrentUser,
    session: DbSession,
) -> FacilityComplianceProfileRead:
    service = _service(session)
    obligation_ids = [UUID(oid) for oid in payload.get("obligation_ids", [])]
    profile = service.link_obligations_to_facility_profile(
        current_user=current_user,
        profile_id=profile_id,
        obligation_ids=obligation_ids,
    )
    return serialize_facility_profile(profile)
