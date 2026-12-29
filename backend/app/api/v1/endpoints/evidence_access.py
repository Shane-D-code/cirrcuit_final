"""Phase 2: Evidence access grant API endpoints (Module F)."""

import uuid

from fastapi import APIRouter, status

from app.api.dependencies import (
    CurrentUser,
    EvidenceAccessGrantServiceDep,
)
from app.schemas.governance import (
    EvidenceAccessGrantCreate,
    EvidenceAccessGrantRead,
)

router = APIRouter(prefix="/evidence-access-grants", tags=["evidence-access-grants"])


@router.get(
    "",
    response_model=list[EvidenceAccessGrantRead],
    summary="List access grants for a document (document owner only)",
)
def list_grants_for_document(
    document_id: uuid.UUID,
    actor: CurrentUser,
    service: EvidenceAccessGrantServiceDep,
) -> list[EvidenceAccessGrantRead]:
    grants = service.list_for_document(actor, document_id)
    return [EvidenceAccessGrantRead.model_validate(g) for g in grants]


@router.get(
    "/active",
    response_model=list[EvidenceAccessGrantRead],
    summary="List active access grants for a document (document owner only)",
)
def list_active_grants_for_document(
    document_id: uuid.UUID,
    actor: CurrentUser,
    service: EvidenceAccessGrantServiceDep,
) -> list[EvidenceAccessGrantRead]:
    grants = service.list_active_for_document(actor, document_id)
    return [EvidenceAccessGrantRead.model_validate(g) for g in grants]


@router.post(
    "",
    response_model=EvidenceAccessGrantRead,
    status_code=status.HTTP_201_CREATED,
    summary="Grant access to a document for a party",
)
def create_grant(
    payload: EvidenceAccessGrantCreate,
    actor: CurrentUser,
    service: EvidenceAccessGrantServiceDep,
) -> EvidenceAccessGrantRead:
    grant = service.create_grant(actor, payload)
    return EvidenceAccessGrantRead.model_validate(grant)


@router.post(
    "/{grant_id}/revoke",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke an evidence access grant",
)
def revoke_grant(
    grant_id: uuid.UUID,
    actor: CurrentUser,
    service: EvidenceAccessGrantServiceDep,
) -> None:
    service.revoke_grant(actor, grant_id)
