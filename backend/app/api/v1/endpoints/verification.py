"""Phase 2: Organisation verification API endpoints (Module D).

Verification workflow: DRAFT -> SUBMITTED -> UNDER_REVIEW -> VERIFIED / REJECTED -> SUSPENDED
Verification must be performed by authorised platform operators (ADMIN).
"""

import uuid

from fastapi import APIRouter

from app.api.dependencies import AdminUser, CurrentUser, VerificationServiceDep
from app.core.exceptions import ForbiddenError
from app.models.user import UserRole
from app.schemas.governance import (
    OrganisationVerificationRead,
    OrganisationVerificationReview,
    OrganisationVerificationSubmit,
)

router = APIRouter(prefix="/verification", tags=["verification"])


def _require_platform_operator(actor: AdminUser) -> None:
    if actor.role is not UserRole.ADMIN:
        raise ForbiddenError(
            "insufficient_permissions",
            "Only platform operators can perform this action.",
        )


# Specific routes must come before the {organisation_id} path parameter route
# to avoid FastAPI matching "queue" or "me" as a UUID.
@router.get(
    "/queue",
    response_model=list[OrganisationVerificationRead],
    summary="List organisations awaiting verification review (platform operators only)",
)
def verification_queue(
    actor: AdminUser,
    service: VerificationServiceDep,
    status: str = "SUBMITTED",
) -> list[OrganisationVerificationRead]:
    _require_platform_operator(actor)
    return service.list_for_review(actor, status=status if status else None)


@router.get(
    "/me",
    response_model=OrganisationVerificationRead,
    summary="Get the caller's organisation verification status",
)
def get_my_verification(
    actor: CurrentUser,
    service: VerificationServiceDep,
) -> OrganisationVerificationRead:
    return service.get_verification(actor, actor.organisation_id)


@router.get(
    "/{organisation_id}",
    response_model=OrganisationVerificationRead,
    summary="Get an organisation's verification status (administrators only)",
)
def get_verification(
    organisation_id: uuid.UUID,
    actor: AdminUser,
    service: VerificationServiceDep,
) -> OrganisationVerificationRead:
    return service.get_verification(actor, organisation_id)


@router.post(
    "/submit",
    response_model=OrganisationVerificationRead,
    summary="Submit the caller's organisation for verification",
)
def submit_for_verification(
    payload: OrganisationVerificationSubmit,
    actor: CurrentUser,
    service: VerificationServiceDep,
) -> OrganisationVerificationRead:
    return service.submit_for_verification(actor, actor.organisation_id, payload)


@router.post(
    "/{organisation_id}/start-review",
    response_model=OrganisationVerificationRead,
    summary="Start reviewing a submitted organisation (platform operators only)",
)
def start_review(
    organisation_id: uuid.UUID,
    actor: AdminUser,
    service: VerificationServiceDep,
) -> OrganisationVerificationRead:
    _require_platform_operator(actor)
    return service.start_review(actor, organisation_id)


@router.post(
    "/{organisation_id}/review",
    response_model=OrganisationVerificationRead,
    summary="Review (approve/reject) an organisation (platform operators only)",
)
def review_verification(
    organisation_id: uuid.UUID,
    payload: OrganisationVerificationReview,
    actor: AdminUser,
    service: VerificationServiceDep,
) -> OrganisationVerificationRead:
    _require_platform_operator(actor)
    return service.review_verification(actor, organisation_id, payload)
