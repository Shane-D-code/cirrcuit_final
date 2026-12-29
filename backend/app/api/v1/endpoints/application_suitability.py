"""API endpoints for the material-application compatibility & suitability engine.

Endpoints:
- GET/POST /material-intelligence/applications/
- GET/PATCH/DELETE /material-intelligence/applications/{id}
- GET/POST /material-intelligence/applications/{id}/requirements/
- GET/PATCH/DELETE /material-intelligence/applications/{id}/requirements/{req_id}
- POST /material-intelligence/suitability/evaluate
- GET /material-intelligence/suitability/
- GET /material-intelligence/suitability/{id}
- PATCH /material-intelligence/suitability/{id}/status
- GET /material-intelligence/suitability/{id}/requirements
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.material_profile import MaterialProfile
from app.models.standard import Standard, StandardClause, StandardEdition
from app.models.user import UserRole
from app.modules.material_intelligence.services.application_service import (
    ApplicationService,
)
from app.modules.material_intelligence.services.suitability_service import (
    OUTCOME_EVIDENCE_MISSING,
    OUTCOME_NOT_SATISFIED,
    OUTCOME_PARTIALLY_SATISFIED,
    OUTCOME_REQUIRES_TECHNICAL_REVIEW,
    OUTCOME_SATISFIED,
    SuitabilityService,
)
from app.schemas.application_suitability import (
    ApplicationRequirementAssessmentRead,
    ApplicationRequirementCreate,
    ApplicationRequirementRead,
    ApplicationRequirementUpdate,
    IndustrialApplicationCreate,
    IndustrialApplicationRead,
    IndustrialApplicationUpdate,
    MaterialApplicationSuitabilityRead,
    MaterialApplicationSuitabilityUpdate,
    MultiApplicationComparisonRequest,
    MultiApplicationComparisonResponse,
    SuitabilityAssessmentRequest,
    SuitabilityAssessmentResponse,
    serialize_application,
    serialize_requirement,
    serialize_requirement_assessment,
    serialize_suitability,
)

router = APIRouter(prefix="/material-intelligence", tags=["material-intelligence"])

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}


def _require_write_role(user: Any) -> None:
    if user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to perform this action.",
        )


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


# ── Industrial Application Endpoints ────────────────────────────────────────


@router.get(
    "/applications",
    response_model=list[IndustrialApplicationRead],
    summary="List industrial applications visible to the organisation",
)
def list_applications(
    current_user: CurrentUser,
    session: DbSession,
    scope: str | None = None,
    industrial_sector: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    limit: int = 100,
) -> list[IndustrialApplicationRead]:
    """List industrial applications visible to the caller's organisation.

    Returns GLOBAL applications plus ORGANISATION-scoped applications
    belonging to the caller's organisation.
    """
    service = ApplicationService(session)
    applications = service.list_applications(
        organisation_id=current_user.organisation_id,
        scope=scope,
        industrial_sector=industrial_sector,
        is_active=is_active,
        search=search,
        limit=limit,
    )
    return [serialize_application(app) for app in applications]


@router.post(
    "/applications",
    response_model=IndustrialApplicationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an industrial application",
)
def create_application(
    payload: IndustrialApplicationCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> IndustrialApplicationRead:
    """Create a new industrial application (possible industrial use of a material)."""
    _require_write_role(current_user)
    service = ApplicationService(session)
    app = service.create_application(
        application_code=payload.application_code,
        preferred_name=payload.preferred_name,
        description=payload.description,
        industrial_sector=payload.industrial_sector,
        scope=payload.scope,
        organisation_id=payload.organisation_id,
        ontology_version=payload.ontology_version,
        is_active=payload.is_active,
        current_user=current_user,
    )
    return serialize_application(app)


@router.get(
    "/applications/{application_id}",
    response_model=IndustrialApplicationRead,
    summary="Get an industrial application by ID",
)
def get_application(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> IndustrialApplicationRead:
    """Get an industrial application by ID."""
    service = ApplicationService(session)
    app = service.get_application(application_id)
    if app is None:
        raise NotFoundError("application_not_found", "Application not found.")
    service.ensure_application_read_access(app, current_user)
    return serialize_application(app)


@router.patch(
    "/applications/{application_id}",
    response_model=IndustrialApplicationRead,
    summary="Update an industrial application",
)
def update_application(
    application_id: uuid.UUID,
    payload: IndustrialApplicationUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> IndustrialApplicationRead:
    """Update an industrial application."""
    _require_write_role(current_user)
    service = ApplicationService(session)
    app = service.get_application(application_id)
    if app is None:
        raise NotFoundError("application_not_found", "Application not found.")
    updates = payload.model_dump(exclude_unset=True)
    app = service.update_application(app, current_user=current_user, **updates)
    return serialize_application(app)


@router.delete(
    "/applications/{application_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate (soft-delete) an industrial application",
)
def delete_application(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> None:
    """Deactivate an industrial application (marks is_active=false)."""
    _require_write_role(current_user)
    service = ApplicationService(session)
    app = service.get_application(application_id)
    if app is None:
        raise NotFoundError("application_not_found", "Application not found.")
    service.delete_application(app, current_user=current_user)


# ── Application Requirement Endpoints ───────────────────────────────────────


@router.get(
    "/applications/{application_id}/requirements",
    response_model=list[ApplicationRequirementRead],
    summary="List technical requirements for an application",
)
def list_requirements(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> list[ApplicationRequirementRead]:
    """List the technical requirements relevant to an industrial application."""
    service = ApplicationService(session)
    requirements = service.list_requirements(
        application_id=application_id, current_user=current_user
    )
    return [serialize_requirement(req) for req in requirements]


@router.post(
    "/applications/{application_id}/requirements",
    response_model=ApplicationRequirementRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a technical requirement to an application",
)
def create_requirement(
    application_id: uuid.UUID,
    payload: ApplicationRequirementCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicationRequirementRead:
    """Add a technical requirement to an industrial application."""
    _require_write_role(current_user)
    service = ApplicationService(session)
    req = service.create_requirement(
        application_id=application_id,
        requirement_code=payload.requirement_code,
        preferred_name=payload.preferred_name,
        description=payload.description,
        requirement_type=payload.requirement_type,
        property_definition_id=payload.property_definition_id,
        required_value=payload.required_value,
        required_unit=payload.required_unit,
        min_value=payload.min_value,
        max_value=payload.max_value,
        is_mandatory=payload.is_mandatory,
        test_method=payload.test_method,
        test_standard=payload.test_standard,
        measurement_basis=payload.measurement_basis,
        conditions_description=payload.conditions_description,
        notes=payload.notes,
        standard_clause_id=payload.standard_clause_id,
        current_user=current_user,
    )
    return serialize_requirement(req)


@router.get(
    "/applications/{application_id}/requirements/{requirement_id}",
    response_model=ApplicationRequirementRead,
    summary="Get a technical requirement by ID",
)
def get_requirement(
    application_id: uuid.UUID,
    requirement_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicationRequirementRead:
    """Get a technical requirement by ID."""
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
    return serialize_requirement(req)


@router.patch(
    "/applications/{application_id}/requirements/{requirement_id}",
    response_model=ApplicationRequirementRead,
    summary="Update a technical requirement",
)
def update_requirement(
    application_id: uuid.UUID,
    requirement_id: uuid.UUID,
    payload: ApplicationRequirementUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> ApplicationRequirementRead:
    """Update a technical requirement."""
    _require_write_role(current_user)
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
    updates = payload.model_dump(exclude_unset=True)
    req = service.update_requirement(req, current_user=current_user, **updates)
    return serialize_requirement(req)


@router.delete(
    "/applications/{application_id}/requirements/{requirement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a technical requirement",
)
def delete_requirement(
    application_id: uuid.UUID,
    requirement_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> None:
    """Delete a technical requirement."""
    _require_write_role(current_user)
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
    service.delete_requirement(req, current_user=current_user)


# ── Suitability Assessment Endpoints ────────────────────────────────────────


@router.post(
    "/suitability/evaluate",
    response_model=SuitabilityAssessmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Evaluate a material profile against an application",
)
def evaluate_suitability(
    payload: SuitabilityAssessmentRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> SuitabilityAssessmentResponse:
    """Create or refresh a suitability assessment for a material profile against
    an industrial application, evaluating every technical requirement against the
    available material evidence.

    The engine:
    1. Finds the best matching material observation for each requirement.
    2. Compares it using the existing comparability engine (property, units,
       conditions, basis).
    3. Determines an outcome (SATISFIED / PARTIALLY_SATISFIED / NOT_SATISFIED /
       EVIDENCE_MISSING / REQUIRES_TECHNICAL_REVIEW).
    4. Records rationale, uncertainty notes, comparability grade, and further
       testing required for each requirement.
    5. Computes an overall suitability outcome and score.

    No scientific thresholds are invented; no automatic certification is issued.
    """
    service = SuitabilityService(session)
    profile = session.get(MaterialProfile, payload.material_profile_id)
    if profile is None:
        raise NotFoundError("material_profile_not_found", "Material profile not found.")
    # Ensure the caller can read the profile (organisation isolation).
    if not profile.is_global_reference and (
        profile.organisation_id != current_user.organisation_id
    ):
        raise ForbiddenError(
            "cross_tenant_access",
            "You do not have access to this material profile.",
        )

    assessment = service.create_assessment(
        material_profile_id=payload.material_profile_id,
        application_id=payload.application_id,
        current_user_id=current_user.id,
        current_user_organisation_id=current_user.organisation_id,
    )
    assessment = service.evaluate_assessment(
        assessment_id=assessment.id, current_user=current_user
    )

    req_assessments = service.get_requirement_assessments(
        assessment_id=assessment.id, current_user=current_user
    )
    # Load requirements to enrich with names/types and standard clause detail.
    requirement_map: dict[uuid.UUID, Any] = {}
    standard_detail_map: dict[uuid.UUID, dict[str, str | None]] = {}
    from app.models.industrial_application import ApplicationRequirement

    for ra in req_assessments:
        req = session.get(ApplicationRequirement, ra.requirement_id)
        if req is not None:
            requirement_map[ra.requirement_id] = req
            if req.standard_clause_id is not None:
                clause = session.get(StandardClause, req.standard_clause_id)
                if clause is not None:
                    edition = session.get(StandardEdition, clause.edition_id)
                    standard = None
                    if edition is not None:
                        standard = session.get(Standard, edition.standard_id)
                    standard_detail_map[ra.requirement_id] = {
                        "standard_id": standard.standard_id if standard else None,
                        "edition": edition.edition if edition else None,
                        "clause": (
                            f"{clause.clause_number}"
                            + (
                                f".{clause.subclause_number}"
                                if clause.subclause_number
                                else ""
                            )
                        ),
                    }

    return SuitabilityAssessmentResponse(
        assessment=serialize_suitability(assessment),
        requirement_assessments=[
            serialize_requirement_assessment(
                ra,
                requirement_map.get(ra.requirement_id),
                standard_detail_map.get(ra.requirement_id),
            )
            for ra in req_assessments
        ],
    )


@router.get(
    "/suitability",
    response_model=list[MaterialApplicationSuitabilityRead],
    summary="List suitability assessments for the organisation",
)
def list_suitability_assessments(
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: uuid.UUID | None = None,
    application_id: uuid.UUID | None = None,
    status: str | None = None,
    limit: int = 100,
) -> list[MaterialApplicationSuitabilityRead]:
    """List suitability assessments visible to the caller's organisation."""
    service = SuitabilityService(session)
    assessments = service.list_assessments(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        application_id=application_id,
        status=status,
        limit=limit,
    )
    return [serialize_suitability(a) for a in assessments]


@router.get(
    "/suitability/{assessment_id}",
    response_model=MaterialApplicationSuitabilityRead,
    summary="Get a suitability assessment by ID",
)
def get_suitability_assessment(
    assessment_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialApplicationSuitabilityRead:
    """Get a suitability assessment by ID."""
    service = SuitabilityService(session)
    assessment = service.get_assessment(assessment_id)
    if assessment is None:
        raise NotFoundError(
            "suitability_assessment_not_found", "Suitability assessment not found."
        )
    if assessment.organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access",
            "You cannot view an assessment from another organisation.",
        )
    return serialize_suitability(assessment)


@router.patch(
    "/suitability/{assessment_id}/status",
    response_model=MaterialApplicationSuitabilityRead,
    summary="Update a suitability assessment status",
)
def update_suitability_status(
    assessment_id: uuid.UUID,
    payload: MaterialApplicationSuitabilityUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialApplicationSuitabilityRead:
    """Update the status of a suitability assessment (DRAFT / COMPLETED / REQUIRES_REVIEW)."""
    service = SuitabilityService(session)
    assessment = service.get_assessment(assessment_id)
    if assessment is None:
        raise NotFoundError(
            "suitability_assessment_not_found", "Suitability assessment not found."
        )
    if assessment.organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access",
            "You cannot update an assessment from another organisation.",
        )
    assessment = service.update_assessment_status(
        assessment,
        status=payload.assessment_status,
        current_user=current_user,
    )
    return serialize_suitability(assessment)


@router.get(
    "/suitability/{assessment_id}/requirements",
    response_model=list[ApplicationRequirementAssessmentRead],
    summary="List per-requirement assessments for a suitability assessment",
)
def list_requirement_assessments(
    assessment_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> list[ApplicationRequirementAssessmentRead]:
    """List the per-requirement assessment outcomes for a suitability assessment."""
    service = SuitabilityService(session)
    assessment = service.get_assessment(assessment_id)
    if assessment is None:
        raise NotFoundError(
            "suitability_assessment_not_found", "Suitability assessment not found."
        )
    if assessment.organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access",
            "You cannot view assessments from another organisation.",
        )
    req_assessments = service.get_requirement_assessments(
        assessment_id=assessment_id, current_user=current_user
    )
    from app.models.industrial_application import ApplicationRequirement

    requirement_map: dict[uuid.UUID, Any] = {}
    standard_detail_map: dict[uuid.UUID, dict[str, str | None]] = {}
    for ra in req_assessments:
        req = session.get(ApplicationRequirement, ra.requirement_id)
        if req is not None:
            requirement_map[ra.requirement_id] = req
            if req.standard_clause_id is not None:
                clause = session.get(StandardClause, req.standard_clause_id)
                if clause is not None:
                    edition = session.get(StandardEdition, clause.edition_id)
                    standard = None
                    if edition is not None:
                        standard = session.get(Standard, edition.standard_id)
                    standard_detail_map[ra.requirement_id] = {
                        "standard_id": standard.standard_id if standard else None,
                        "edition": edition.edition if edition else None,
                        "clause": (
                            f"{clause.clause_number}"
                            + (
                                f".{clause.subclause_number}"
                                if clause.subclause_number
                                else ""
                            )
                        ),
                    }
    return [
        serialize_requirement_assessment(
            ra,
            requirement_map.get(ra.requirement_id),
            standard_detail_map.get(ra.requirement_id),
        )
        for ra in req_assessments
    ]


# ── Multi-application comparison ────────────────────────────────────────────


@router.post(
    "/suitability/compare-multi",
    response_model=MultiApplicationComparisonResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate one material profile against multiple applications",
)
def compare_multi_application(
    payload: MultiApplicationComparisonRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> MultiApplicationComparisonResponse:
    """Evaluate one material profile against multiple industrial applications.

    Returns per-application suitability outcomes so an engineer can compare how
    a single material performs across several potential uses. Each application
    is evaluated independently: a failure in one application does not affect
    another, and a failed mandatory requirement is never presented as suitable.
    """
    service = SuitabilityService(session)
    results = service.compare_multi_application(
        material_profile_id=payload.material_profile_id,
        application_ids=payload.application_ids,
        current_user=current_user,
    )

    comparison_results = []
    for assessment, req_assessments in results:
        from app.models.industrial_application import ApplicationRequirement
        from app.models.standard import Standard, StandardClause, StandardEdition

        requirement_map: dict[uuid.UUID, Any] = {}
        standard_detail_map: dict[uuid.UUID, dict[str, str | None]] = {}
        for ra in req_assessments:
            req = session.get(ApplicationRequirement, ra.requirement_id)
            if req is not None:
                requirement_map[ra.requirement_id] = req
                if req.standard_clause_id is not None:
                    clause = session.get(StandardClause, req.standard_clause_id)
                    if clause is not None:
                        edition = session.get(StandardEdition, clause.edition_id)
                        standard = None
                        if edition is not None:
                            standard = session.get(Standard, edition.standard_id)
                        standard_detail_map[ra.requirement_id] = {
                            "standard_id": standard.standard_id if standard else None,
                            "edition": edition.edition if edition else None,
                            "clause": (
                                f"{clause.clause_number}"
                                + (
                                    f".{clause.subclause_number}"
                                    if clause.subclause_number
                                    else ""
                                )
                            ),
                        }

        comparison_results.append(
            {
                "assessment": serialize_suitability(assessment),
                "requirement_assessments": [
                    serialize_requirement_assessment(
                        ra,
                        requirement_map.get(ra.requirement_id),
                        standard_detail_map.get(ra.requirement_id),
                    )
                    for ra in req_assessments
                ],
            }
        )

    return MultiApplicationComparisonResponse(
        material_profile_id=str(payload.material_profile_id),
        results=comparison_results,
    )


# ── Outcome constants exported for documentation/tests ──────────────────────

__all__ = [
    "OUTCOME_EVIDENCE_MISSING",
    "OUTCOME_NOT_SATISFIED",
    "OUTCOME_PARTIALLY_SATISFIED",
    "OUTCOME_REQUIRES_TECHNICAL_REVIEW",
    "OUTCOME_SATISFIED",
]
