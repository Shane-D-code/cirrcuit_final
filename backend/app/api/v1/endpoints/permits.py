"""Phase 2: Facility permit API endpoints (Module E)."""

import uuid

from fastapi import APIRouter, Query, status

from app.api.dependencies import AdminUser, CurrentUser, PermitServiceDep
from app.core.exceptions import ForbiddenError
from app.models.user import UserRole
from app.schemas.governance import PermitCreate, PermitRead, PermitReview, PermitUpdate

router = APIRouter(prefix="/permits", tags=["permits"])


def _require_platform_operator(actor: AdminUser) -> None:
    if actor.role is not UserRole.ADMIN:
        raise ForbiddenError(
            "insufficient_permissions",
            "Only platform operators can perform this action.",
        )


# Specific routes must come before {permit_id} path parameter route.
@router.get(
    "/expiring",
    response_model=list[PermitRead],
    summary="List permits expiring within N days (platform operators only)",
)
def list_expiring_permits(
    actor: AdminUser,
    service: PermitServiceDep,
    days: int = Query(default=30, ge=1, le=365),
) -> list[PermitRead]:
    _require_platform_operator(actor)
    permits = service.list_expiring(actor, days=days)
    return [PermitRead.model_validate(p) for p in permits]


@router.get(
    "/expired",
    response_model=list[PermitRead],
    summary="List expired permits (platform operators only)",
)
def list_expired_permits(
    actor: AdminUser,
    service: PermitServiceDep,
) -> list[PermitRead]:
    _require_platform_operator(actor)
    permits = service.list_expired(actor)
    return [PermitRead.model_validate(p) for p in permits]


@router.get(
    "",
    response_model=list[PermitRead],
    summary="List permits for the caller's organisation",
)
def list_permits(
    actor: CurrentUser,
    service: PermitServiceDep,
    organisation_id: uuid.UUID | None = None,
) -> list[PermitRead]:
    target_org = organisation_id or actor.organisation_id
    if actor.role is not UserRole.ADMIN and actor.organisation_id != target_org:
        raise ForbiddenError(
            "insufficient_permissions",
            "You can only view permits for your own organisation.",
        )
    permits = service.list_for_organisation(actor, target_org)
    return [PermitRead.model_validate(p) for p in permits]


@router.get(
    "/{permit_id}",
    response_model=PermitRead,
    summary="Get a permit by ID",
)
def get_permit(
    permit_id: uuid.UUID,
    actor: CurrentUser,
    service: PermitServiceDep,
) -> PermitRead:
    permit = service.get(actor, permit_id)
    return PermitRead.model_validate(permit)


@router.post(
    "",
    response_model=PermitRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a permit for a facility",
)
def create_permit(
    payload: PermitCreate,
    actor: CurrentUser,
    service: PermitServiceDep,
) -> PermitRead:
    permit = service.create_permit(actor, payload)
    return PermitRead.model_validate(permit)


@router.patch(
    "/{permit_id}",
    response_model=PermitRead,
    summary="Update a permit",
)
def update_permit(
    permit_id: uuid.UUID,
    payload: PermitUpdate,
    actor: CurrentUser,
    service: PermitServiceDep,
) -> PermitRead:
    permit = service.update_permit(actor, permit_id, payload)
    return PermitRead.model_validate(permit)


@router.post(
    "/{permit_id}/review",
    response_model=PermitRead,
    summary="Review a permit (approve/reject) - platform operators only",
)
def review_permit(
    permit_id: uuid.UUID,
    payload: PermitReview,
    actor: AdminUser,
    service: PermitServiceDep,
) -> PermitRead:
    _require_platform_operator(actor)
    permit = service.review_permit(actor, permit_id, payload)
    return PermitRead.model_validate(permit)
