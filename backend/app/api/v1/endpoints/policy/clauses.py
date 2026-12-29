"""Policy clause API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError
from app.models.user import UserRole
from app.modules.policy.schemas.policy_clause import (
    PolicyClauseCreate,
    PolicyClauseRead,
    serialize_clause,
)
from app.modules.policy.services import PolicyExtractionService

router = APIRouter(prefix="/policy/clauses", tags=["policy-clauses"])

_WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})
_REVIEW_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST})


def _service(session: DbSession) -> PolicyExtractionService:
    return PolicyExtractionService(session)


def _require_write(current_user: CurrentUser) -> None:
    if current_user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to modify policy clauses.",
        )


def _require_review(current_user: CurrentUser) -> None:
    if current_user.role not in _REVIEW_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "Only administrators and analysts may review or publish policy clauses.",
        )


@router.post(
    "",
    response_model=PolicyClauseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a policy clause",
)
def create_clause(
    payload: PolicyClauseCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PolicyClauseRead:
    _require_write(current_user)
    service = _service(session)
    # Use the extraction service to promote/create via an extraction-backed path.
    # Direct clause creation requires an approved extraction; this endpoint is a
    # structured create for reviewed clause definitions.
    from app.modules.policy.models.policy_clause import PolicyClause

    clause = PolicyClause(
        organisation_id=current_user.organisation_id,
        document_id=payload.document_id,
        document_version_id=payload.document_version_id,
        clause_reference=payload.clause_reference.strip(),
        clause_title=payload.clause_title,
        clause_type=payload.clause_type,
        clause_text=payload.clause_text,
        page_number=payload.page_number,
        section_heading=payload.section_heading,
        bounding_box=payload.bounding_box,
        extraction_confidence=payload.extraction_confidence,
        verification_status=payload.verification_status,
        review_status=payload.review_status,
        supersedes_clause_id=payload.supersedes_clause_id,
    )
    service._session.add(clause)
    service._session.commit()
    service._session.refresh(clause)
    record_audit(
        service=service,
        current_user=current_user,
        action="policy.clause_created",
        entity_type="policy_clause",
        entity_id=clause.id,
        metadata={
            "document_id": str(payload.document_id),
            "clause_reference": clause.clause_reference,
            "clause_type": clause.clause_type,
        },
    )
    return serialize_clause(clause)


@router.get(
    "",
    response_model=list[PolicyClauseRead],
    summary="List policy clauses",
)
def list_clauses(
    current_user: CurrentUser,
    session: DbSession,
    document_id: uuid.UUID | None = None,
    clause_type: str | None = None,
    review_status: str | None = None,
    verification_status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[PolicyClauseRead]:
    service = _service(session)
    # PolicyExtractionService doesn't expose clause list; use the document
    # service's repo via a lightweight query. Reuse PolicyExtractionService
    # session but query clauses directly.
    from sqlalchemy import or_, select

    from app.modules.policy.models.policy_clause import PolicyClause

    stmt = select(PolicyClause).where(
        or_(
            PolicyClause.organisation_id.is_(None),
            PolicyClause.organisation_id == current_user.organisation_id,
        )
    )
    if document_id is not None:
        stmt = stmt.where(PolicyClause.document_id == document_id)
    if clause_type is not None:
        stmt = stmt.where(PolicyClause.clause_type == clause_type)
    if review_status is not None:
        stmt = stmt.where(PolicyClause.review_status == review_status)
    if verification_status is not None:
        stmt = stmt.where(PolicyClause.verification_status == verification_status)
    stmt = (
        stmt.order_by(PolicyClause.clause_reference.asc()).offset(offset).limit(limit)
    )
    rows = service._session.scalars(stmt).all()
    return [serialize_clause(c) for c in rows]


def record_audit(
    service: PolicyExtractionService,
    current_user: CurrentUser,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID,
    metadata: dict,
) -> None:
    from app.services.audit_service import record_audit_event

    record_audit_event(
        service._session,
        organisation_id=current_user.organisation_id,
        actor_user_id=current_user.id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata=metadata,
    )
