"""Phase 2: Organisation membership API endpoints."""

import uuid

from fastapi import APIRouter, status

from app.api.dependencies import (
    AdminUser,
    CurrentUser,
    MembershipServiceDep,
)
from app.core.exceptions import ForbiddenError
from app.schemas.governance import (
    MembershipCreate,
    MembershipRead,
    MembershipSwitch,
    MembershipUpdate,
)

router = APIRouter(prefix="/memberships", tags=["memberships"])


@router.get(
    "",
    response_model=list[MembershipRead],
    summary="List memberships for the caller's organisation",
)
def list_memberships(
    actor: CurrentUser,
    service: MembershipServiceDep,
    organisation_id: uuid.UUID | None = None,
) -> list[MembershipRead]:
    target_org = organisation_id or actor.organisation_id
    memberships = service.list_for_organisation(actor, target_org)
    return [MembershipRead.model_validate(m) for m in memberships]


@router.get(
    "/me",
    response_model=list[MembershipRead],
    summary="List the caller's active memberships across organisations",
)
def list_my_memberships(
    actor: CurrentUser,
    service: MembershipServiceDep,
) -> list[MembershipRead]:
    memberships = service.list_active_for_user(actor.id)
    return [MembershipRead.model_validate(m) for m in memberships]


@router.post(
    "",
    response_model=MembershipRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a membership (administrators only)",
)
def create_membership(
    payload: MembershipCreate,
    actor: AdminUser,
    service: MembershipServiceDep,
) -> MembershipRead:
    membership = service.create_membership(actor, payload)
    return MembershipRead.model_validate(membership)


@router.patch(
    "/{membership_id}",
    response_model=MembershipRead,
    summary="Update a membership status or role (administrators only)",
)
def update_membership(
    membership_id: uuid.UUID,
    payload: MembershipUpdate,
    actor: AdminUser,
    service: MembershipServiceDep,
) -> MembershipRead:
    membership = service.update_membership(actor, membership_id, payload)
    return MembershipRead.model_validate(membership)


@router.post(
    "/{membership_id}/revoke",
    response_model=MembershipRead,
    summary="Revoke a membership (administrators only)",
)
def revoke_membership(
    membership_id: uuid.UUID,
    actor: AdminUser,
    service: MembershipServiceDep,
) -> MembershipRead:
    membership = service.revoke_membership(actor, membership_id)
    return MembershipRead.model_validate(membership)


@router.post(
    "/switch",
    response_model=dict,
    summary="Switch the caller's active organisation context",
)
def switch_organisation(
    payload: MembershipSwitch,
    actor: CurrentUser,
    service: MembershipServiceDep,
) -> dict:
    """Switch the caller's active tenant context to the given organisation.

    The caller must have an ACTIVE membership in the target organisation.
    """
    membership = service.get_for_user_org(actor.id, payload.organisation_id)
    if membership is None or membership.status != "ACTIVE":
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have an active membership in this organisation.",
        )

    return {
        "organisation_id": payload.organisation_id,
        "membership_id": membership.id,
        "role": membership.role,
        "message": "Active organisation context updated. Refresh your access token to reflect the change.",
    }
