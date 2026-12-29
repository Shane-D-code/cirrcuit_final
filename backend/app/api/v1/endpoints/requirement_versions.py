"""API endpoints for application requirement versioning.

Endpoints:
- GET /material-intelligence/applications/{app_id}/requirements/{req_id}/versions
- GET /material-intelligence/applications/{app_id}/requirements/{req_id}/versions/{version_id}
- POST /material-intelligence/applications/{app_id}/requirements/{req_id}/versions
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.user import UserRole
from app.modules.material_intelligence.services.application_service import (
    ApplicationService,
)
from app.schemas.application_requirement_version import (
    ApplicationRequirementVersionListResponse,
    ApplicationRequirementVersionRead,
    RequirementVersionCreateRequest,
    serialize_requirement_version,
)

router = APIRouter(prefix="/material-intelligence", tags=["material-intelligence"])

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}


def _require_write(user: Any) -> None:
    if user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to perform this action.",
        )


@router.get(
    "/applications/{application_id}/requirements/{requirement_id}/versions",
    response_model=ApplicationRequirementVersionListResponse,
    summary="List requirement versions",
)
def list_requirement_versions(
    application_id: uuid.UUID,
    requirement_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicationRequirementVersionListResponse:
    """List all versions for a specific requirement."""
    service = ApplicationService(session)
    req = service.get_requirement(requirement_id)
    if req is None:
        raise NotFoundError("requirement_not_found", "Requirement not found.")
    if str(req.application_id) != str(application_id):
        raise NotFoundError(
            "requirement_not_found",
            "Requirement does not belong to this application.",
        )
    app = service.get_application(application_id)
    if app is None:
        raise NotFoundError("application_not_found", "Application not found.")
    service.ensure_application_read_access(app, current_user)

    versions = service.list_requirement_versions(requirement_id)
    return ApplicationRequirementVersionListResponse(
        items=[serialize_requirement_version(v) for v in versions],
        total=len(versions),
    )


@router.get(
    "/applications/{application_id}/requirements/{requirement_id}/versions/{version_id}",
    response_model=ApplicationRequirementVersionRead,
    summary="Get a requirement version by ID",
)
def get_requirement_version(
    application_id: uuid.UUID,
    requirement_id: uuid.UUID,
    version_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicationRequirementVersionRead:
    """Get a specific requirement version."""
    service = ApplicationService(session)
    req = service.get_requirement(requirement_id)
    if req is None:
        raise NotFoundError("requirement_not_found", "Requirement not found.")
    if str(req.application_id) != str(application_id):
        raise NotFoundError(
            "requirement_not_found",
            "Requirement does not belong to this application.",
        )
    app = service.get_application(application_id)
    if app is None:
        raise NotFoundError("application_not_found", "Application not found.")
    service.ensure_application_read_access(app, current_user)

    version = service.get_requirement_version(version_id)
    if version is None:
        raise NotFoundError(
            "requirement_version_not_found", "Requirement version not found."
        )
    if str(version.requirement_id) != str(requirement_id):
        raise NotFoundError(
            "requirement_version_not_found",
            "Version does not belong to this requirement.",
        )
    return serialize_requirement_version(version)


@router.post(
    "/applications/{application_id}/requirements/{requirement_id}/versions",
    response_model=ApplicationRequirementVersionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new requirement version snapshot",
)
def create_requirement_version(
    application_id: uuid.UUID,
    requirement_id: uuid.UUID,
    payload: RequirementVersionCreateRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicationRequirementVersionRead:
    """Create a new version snapshot of a requirement without changing its values.

    This allows authorised users to save a version of the current requirement
    state for audit/reproducibility purposes.
    """
    _require_write(current_user)
    service = ApplicationService(session)
    req = service.get_requirement(requirement_id)
    if req is None:
        raise NotFoundError("requirement_not_found", "Requirement not found.")
    if str(req.application_id) != str(application_id):
        raise NotFoundError(
            "requirement_not_found",
            "Requirement does not belong to this application.",
        )
    app = service.get_application(application_id)
    if app is None:
        raise NotFoundError("application_not_found", "Application not found.")
    service.ensure_application_read_access(app, current_user)

    existing_versions = service.list_requirement_versions(requirement_id)
    next_version = len(existing_versions) + 1

    from app.models.application_requirement_version import (
        ApplicationRequirementVersion,
    )

    snapshot_data = {
        "requirement_code": req.requirement_code,
        "preferred_name": req.preferred_name,
        "description": req.description,
        "requirement_type": req.requirement_type,
        "property_definition_id": (
            str(req.property_definition_id) if req.property_definition_id else None
        ),
        "standard_clause_id": (
            str(req.standard_clause_id) if req.standard_clause_id else None
        ),
        "required_value": req.required_value,
        "required_unit": req.required_unit,
        "min_value": req.min_value,
        "max_value": req.max_value,
        "is_mandatory": req.is_mandatory,
        "test_method": req.test_method,
        "test_standard": req.test_standard,
        "measurement_basis": req.measurement_basis,
        "conditions_description": req.conditions_description,
        "notes": req.notes,
    }

    version = ApplicationRequirementVersion(
        requirement_id=req.id,
        version_number=next_version,
        snapshot_data=snapshot_data,
        changed_by_user_id=current_user.id,
        change_reason=payload.change_reason,
    )
    session.add(version)
    session.commit()
    session.refresh(version)
    return serialize_requirement_version(version)
