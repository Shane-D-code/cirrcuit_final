from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentUser, DbSession
from app.schemas.audit import AuditEventRead
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit-events", tags=["audit"])


@router.get(
    "",
    response_model=list[AuditEventRead],
    summary="List recent audit events for the caller's organisation",
)
def list_audit_events(
    current_user: CurrentUser,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[AuditEventRead]:
    service = AuditService(session)
    return service.list_recent(current_user.organisation_id, limit)
