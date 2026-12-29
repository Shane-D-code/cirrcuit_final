"""Phase 2: Organisation invitation API endpoints."""

import uuid

from fastapi import APIRouter, status

from app.api.dependencies import AdminUser, CurrentUser, InvitationServiceDep
from app.core.exceptions import ForbiddenError
from app.schemas.governance import InvitationAccept, InvitationCreate, InvitationRead

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.get(
    "",
    response_model=list[InvitationRead],
    summary="List invitations for the caller's organisation",
)
def list_invitations(
    actor: CurrentUser,
    service: InvitationServiceDep,
    organisation_id: uuid.UUID,
) -> list[InvitationRead]:
    if actor.organisation_id != organisation_id:
        raise ForbiddenError(
            "insufficient_permissions",
            "You can only list invitations for your own organisation.",
        )
    invitations = service.list_for_organisation(actor, organisation_id)
    return [InvitationRead.model_validate(i) for i in invitations]


@router.get(
    "/pending",
    response_model=list[InvitationRead],
    summary="List pending invitations for the caller's organisation",
)
def list_pending_invitations(
    actor: CurrentUser,
    service: InvitationServiceDep,
    organisation_id: uuid.UUID,
) -> list[InvitationRead]:
    if actor.organisation_id != organisation_id:
        raise ForbiddenError(
            "insufficient_permissions",
            "You can only list invitations for your own organisation.",
        )
    invitations = service.list_pending_for_organisation(actor, organisation_id)
    return [InvitationRead.model_validate(i) for i in invitations]


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create an invitation (administrators only)",
)
def create_invitation(
    payload: InvitationCreate,
    actor: AdminUser,
    service: InvitationServiceDep,
) -> dict:
    invitation, raw_token = service.create_invitation(actor, payload)
    return {
        "invitation": InvitationRead.model_validate(invitation),
        "token": raw_token,
        "message": "Deliver the token to the invitee out-of-band (e.g. email).",
    }


@router.post(
    "/accept",
    response_model=dict,
    summary="Accept an invitation",
)
def accept_invitation(
    payload: InvitationAccept,
    actor: CurrentUser,
    service: InvitationServiceDep,
) -> dict:
    membership = service.accept_invitation(actor, payload)
    return {
        "membership_id": membership.id,
        "organisation_id": membership.organisation_id,
        "role": membership.role,
        "message": "Invitation accepted. You are now a member of the organisation.",
    }


@router.post(
    "/{invitation_id}/revoke",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke an invitation (administrators only)",
)
def revoke_invitation(
    invitation_id: uuid.UUID,
    actor: AdminUser,
    service: InvitationServiceDep,
) -> None:
    service.revoke_invitation(actor, invitation_id)
