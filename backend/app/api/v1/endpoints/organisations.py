import uuid

from fastapi import APIRouter, status

from app.api.dependencies import AdminUser, CurrentUser, OrganisationServiceDep
from app.schemas.organisation import (
    OrganisationCreate,
    OrganisationRead,
    OrganisationUpdate,
)

router = APIRouter(prefix="/organisations", tags=["organisations"])


@router.post(
    "",
    response_model=OrganisationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an organisation record (administrators only)",
)
def create_organisation(
    payload: OrganisationCreate,
    actor: AdminUser,
    service: OrganisationServiceDep,
) -> OrganisationRead:
    organisation = service.create_organisation(actor, payload)
    return OrganisationRead.model_validate(organisation)


@router.get(
    "/me", response_model=OrganisationRead, summary="Return the caller's organisation"
)
def get_my_organisation(
    current_user: CurrentUser,
    service: OrganisationServiceDep,
) -> OrganisationRead:
    organisation = service.get_me(current_user)
    return OrganisationRead.model_validate(organisation)


@router.patch(
    "/me",
    response_model=OrganisationRead,
    summary="Update the caller's organisation (administrators only)",
)
def update_my_organisation(
    payload: OrganisationUpdate,
    actor: AdminUser,
    service: OrganisationServiceDep,
) -> OrganisationRead:
    organisation = service.update_me(actor, payload)
    return OrganisationRead.model_validate(organisation)


@router.get(
    "/{organisation_id}",
    response_model=OrganisationRead,
    summary="Return an organisation by ID within the caller's isolation boundary",
)
def get_organisation_by_id(
    organisation_id: uuid.UUID,
    actor: AdminUser,
    service: OrganisationServiceDep,
) -> OrganisationRead:
    organisation = service.get_by_id(actor, organisation_id)
    return OrganisationRead.model_validate(organisation)
