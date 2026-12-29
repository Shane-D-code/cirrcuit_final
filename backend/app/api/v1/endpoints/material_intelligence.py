from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import AppError, ForbiddenError, NotFoundError, ValidationError
from app.models.material_concept import MaterialConcept
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.measurement_condition import MeasurementCondition
from app.models.observation_version import ObservationVersion
from app.models.property_definition import PropertyDefinition
from app.models.user import User, UserRole
from app.modules.material_intelligence.services.material_intelligence_service import (
    MaterialIntelligenceService,
)
from app.modules.material_intelligence.services.property_comparability import (
    ComparisonContext,
)
from app.modules.material_intelligence.services.property_validation import (
    classify_source_reliability,
    validate_property_observation,
)
from app.schemas.material_profile import (
    MaterialProfileCreate,
    MaterialProfileListResponse,
    MaterialProfileRead,
    MaterialProfileSummary,
    MaterialProfileUpdate,
)
from app.schemas.material_property_observation import (
    CompareObservationsRequest,
    MaterialPropertyObservationCreate,
    MaterialPropertyObservationRead,
    MeasurementConditionCreate,
    MeasurementConditionRead,
    ObservationStatus,
    SupersedeObservationRequest,
)
from app.schemas.observation_version import (
    ObservationVersionRead,
)

router = APIRouter(prefix="/material-intelligence", tags=["material-intelligence"])

_WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}


# ── Reference Ontology Schemas ────────────────────────────────────────────


class MaterialConceptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    canonical_code: str = Field(min_length=1, max_length=64)
    preferred_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    material_type: str | None = Field(default=None, max_length=100)
    resource_classification: str | None = Field(default=None, max_length=100)
    physical_form: str | None = Field(default=None, max_length=100)
    canonical_unit_category: str | None = Field(default=None, max_length=100)
    ontology_version: str = Field(default="1.0", min_length=1, max_length=64)
    lifecycle_status: str = Field(default="ACTIVE", min_length=1, max_length=64)


class MaterialConceptRead(BaseModel):
    id: str
    canonical_code: str
    preferred_name: str
    description: str | None
    material_type: str | None
    resource_classification: str | None
    physical_form: str | None
    canonical_unit_category: str | None
    ontology_version: str
    lifecycle_status: str
    created_at: str
    updated_at: str


class PropertyDefinitionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    property_code: str = Field(min_length=1, max_length=64)
    preferred_name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    property_category: str = Field(default="physical", min_length=1, max_length=100)
    data_type: str = Field(default="NUMERIC", min_length=1, max_length=50)
    canonical_unit: str | None = Field(default=None, max_length=64)
    measurement_dimension: str = Field(
        default="dimensionless", min_length=1, max_length=64
    )
    measurement_method: str | None = Field(default=None, max_length=255)
    is_quantitative: bool = True
    is_condition_dependent: bool = False
    is_identity_defining: bool = False
    applicable_material_types: list[str] = Field(default_factory=list)
    valid_measurement_units: list[str] | None = None
    min_value: float | None = None
    max_value: float | None = None
    ontology_version: str = Field(default="1.0", min_length=1, max_length=64)


class PropertyDefinitionRead(BaseModel):
    id: str
    property_code: str
    preferred_name: str
    description: str | None
    property_category: str
    data_type: str
    canonical_unit: str | None
    measurement_dimension: str
    measurement_method: str | None
    is_quantitative: bool
    is_condition_dependent: bool
    is_identity_defining: bool
    applicable_material_types: list[str]
    valid_measurement_units: list[str] | None
    min_value: float | None
    max_value: float | None
    ontology_version: str
    created_at: str
    updated_at: str


# ── Helpers ────────────────────────────────────────────────────────────────


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _parse_dt(value: str | datetime | None, field_name: str) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ValidationError(
                "invalid_datetime",
                f"Invalid ISO 8601 date/time for '{field_name}'.",
            ) from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt


def _require_write_role(user: User) -> None:
    if user.role not in _WRITE_ROLES:
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to perform this action.",
        )


def _require_viewer_role_for_global(user: User, profile_type_or_profile: Any) -> None:
    is_global = (
        profile_type_or_profile == "GLOBAL_REFERENCE"
        if isinstance(profile_type_or_profile, str)
        else bool(getattr(profile_type_or_profile, "is_global_reference", False))
    )
    if is_global and user.role != UserRole.ADMIN:
        raise ForbiddenError(
            "read_only_profile",
            "Global reference profiles are read-only for ordinary users.",
        )


def _ensure_profile_read_access(profile: Any, user: User) -> None:
    if getattr(profile, "is_global_reference", False):
        return
    if profile.organisation_id != user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access",
            "You do not have access to this profile.",
        )


def _ensure_profile_write_access(profile: Any, user: User) -> None:
    _require_write_role(user)
    _ensure_profile_read_access(profile, user)
    _require_viewer_role_for_global(user, profile)


def _get_profile_or_404(service: MaterialIntelligenceService, profile_id: uuid.UUID):
    profile = service.get_profile(profile_id)
    if profile is None:
        raise NotFoundError("material_profile_not_found", "Material profile not found.")
    return profile


def _get_observation_or_404(
    service: MaterialIntelligenceService, observation_id: uuid.UUID
):
    observation = service.get_observation(observation_id)
    if observation is None:
        raise NotFoundError(
            "material_property_observation_not_found", "Observation not found."
        )
    return observation


def _observation_access(
    service: MaterialIntelligenceService, observation: Any, user: User
):
    profile = service.get_profile(observation.material_profile_id)
    if profile is not None:
        _ensure_profile_read_access(profile, user)
    return profile


def _validate_provenance_links(
    session: Session,
    organisation_id: uuid.UUID,
    evidence_record_id: uuid.UUID | None,
    extraction_version_id: uuid.UUID | None,
) -> None:
    if evidence_record_id is not None:
        row = session.execute(
            text("SELECT organisation_id FROM evidence_records WHERE id = :id"),
            {"id": evidence_record_id},
        ).first()
        if row is None:
            raise NotFoundError(
                "evidence_record_not_found", "Evidence record not found."
            )
        if row[0] != organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "Evidence record belongs to another organisation.",
            )
    if extraction_version_id is not None:
        row = session.execute(
            text("SELECT organisation_id FROM extraction_versions WHERE id = :id"),
            {"id": extraction_version_id},
        ).first()
        if row is None:
            raise NotFoundError(
                "extraction_version_not_found",
                "Extraction version not found.",
            )
        if row[0] != organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "Extraction version belongs to another organisation.",
            )


def _serialize_condition(condition: MeasurementCondition) -> MeasurementConditionRead:
    return MeasurementConditionRead(
        id=str(condition.id),
        temperature_celsius=condition.temperature_celsius,
        pressure_pa=condition.pressure_pa,
        moisture_basis=condition.moisture_basis,
        dry_wet_basis=condition.dry_wet_basis,
        sample_preparation=condition.sample_preparation,
        particle_size_fraction=condition.particle_size_fraction,
        test_method=condition.test_method,
        testing_standard=condition.testing_standard,
        instrument_or_laboratory=condition.instrument_or_laboratory,
        measurement_duration_minutes=condition.measurement_duration_minutes,
        environmental_conditions=condition.environmental_conditions,
        created_at=_iso(condition.created_at) or "",
        updated_at=_iso(condition.updated_at) or "",
    )


def _serialize_profile(
    profile: Any, observation_count: int | None = None
) -> MaterialProfileRead:
    return MaterialProfileRead(
        id=str(profile.id),
        material_concept_id=str(profile.material_concept_id),
        organisation_id=str(profile.organisation_id)
        if profile.organisation_id
        else None,
        profile_type=profile.profile_type,
        profile_name=profile.profile_name,
        description=profile.description,
        geographic_scope=profile.geographic_scope,
        industrial_sector=profile.industrial_sector,
        facility_reference=profile.facility_reference,
        source_classification=profile.source_classification,
        profile_status=profile.profile_status,
        created_at=_iso(profile.created_at) or "",
        updated_at=_iso(profile.updated_at) or "",
        observation_count=observation_count,
    )


def _serialize_observation(
    observation: MaterialPropertyObservation,
    session: Session | None = None,
) -> MaterialPropertyObservationRead:
    condition = None
    if observation.measurement_condition_id is not None and session is not None:
        cond_obj = session.get(
            MeasurementCondition, observation.measurement_condition_id
        )
        if cond_obj is not None:
            condition = _serialize_condition(cond_obj)
    elif observation.measurement_condition_id is not None:
        # Try the ORM relationship if already loaded
        cond_obj = getattr(observation, "measurement_condition", None)
        if cond_obj is not None:
            condition = _serialize_condition(cond_obj)

    definition = None
    if session is not None and observation.property_definition_id is not None:
        definition = session.get(PropertyDefinition, observation.property_definition_id)
    validation = validate_property_observation(definition, observation)
    reliability = classify_source_reliability(observation.source_type)

    return MaterialPropertyObservationRead(
        id=str(observation.id),
        material_profile_id=str(observation.material_profile_id),
        material_concept_id=str(observation.material_concept_id),
        property_definition_id=str(observation.property_definition_id),
        property_name=observation.property_name,
        canonical_property=observation.canonical_property,
        raw_value=observation.raw_value,
        numeric_value=observation.numeric_value,
        text_value=observation.text_value,
        boolean_value=observation.boolean_value,
        raw_unit=observation.raw_unit,
        canonical_unit=observation.canonical_unit,
        normalised_value=observation.normalised_value,
        measurement_basis=observation.measurement_basis,
        measurement_method=observation.measurement_method,
        test_standard=observation.test_standard,
        sample_identifier=observation.sample_identifier,
        sample_date=_iso(observation.sample_date),
        measurement_date=_iso(observation.measurement_date),
        observed_at=_iso(observation.observed_at) or "",
        source_type=observation.source_type,
        evidence_record_id=(
            str(observation.evidence_record_id)
            if observation.evidence_record_id
            else None
        ),
        extraction_version_id=(
            str(observation.extraction_version_id)
            if observation.extraction_version_id
            else None
        ),
        organisation_id=str(observation.organisation_id),
        facility_reference=observation.facility_reference,
        observation_status=observation.observation_status,
        confidence_score=observation.confidence_score,
        measurement_condition_id=(
            str(observation.measurement_condition_id)
            if observation.measurement_condition_id
            else None
        ),
        measurement_condition=condition,
        is_superseded=bool(observation.is_superseded),
        superseded_by_version_id=(
            str(observation.superseded_by_version_id)
            if observation.superseded_by_version_id
            else None
        ),
        validation_outcome=validation.outcome.value,
        validation_messages=[*validation.messages, *validation.warnings],
        validation_warnings=list(validation.warnings),
        dimension_compatibility=validation.dimension_compatibility,
        source_reliability_classification=reliability,
        created_at=_iso(observation.created_at) or "",
        updated_at=_iso(observation.updated_at) or "",
    )


def _serialize_version(version: ObservationVersion) -> ObservationVersionRead:
    return ObservationVersionRead(
        id=str(version.id),
        observation_id=str(version.observation_id),
        version_number=version.version_number,
        raw_value=version.raw_value,
        numeric_value=version.numeric_value,
        raw_unit=version.raw_unit,
        canonical_unit=version.canonical_unit,
        measurement_basis=version.measurement_basis,
        measurement_method=version.measurement_method,
        test_standard=version.test_standard,
        sample_identifier=version.sample_identifier,
        sample_date=_iso(version.sample_date),
        measurement_date=_iso(version.measurement_date),
        observed_at=_iso(version.observed_at) or "",
        source_type=version.source_type,
        evidence_id=str(version.evidence_id) if version.evidence_id else None,
        extraction_version_id=(
            str(version.extraction_version_id)
            if version.extraction_version_id
            else None
        ),
        organisation_id=str(version.organisation_id),
        facility_reference=version.facility_reference,
        review_status=version.review_status,
        confidence_score=version.confidence_score,
        correction_reason=version.correction_reason,
        corrected_by_user_id=(
            str(version.corrected_by_user_id) if version.corrected_by_user_id else None
        ),
        created_at=_iso(version.created_at) or "",
    )


def _validate_measurement_condition_reference(
    session: Session,
    condition_id: uuid.UUID | None,
    *,
    organisation_id: uuid.UUID,
    profile_id: uuid.UUID,
) -> None:
    if condition_id is None:
        return
    condition = session.get(MeasurementCondition, condition_id)
    if condition is None:
        raise NotFoundError(
            "measurement_condition_not_found", "Measurement condition not found."
        )
    linked_observation = session.get(
        MaterialPropertyObservation, condition.material_property_observation_id
    )
    if linked_observation is None:
        raise NotFoundError(
            "measurement_condition_not_found", "Measurement condition not found."
        )
    if linked_observation.organisation_id != organisation_id:
        raise ForbiddenError(
            "cross_tenant_access",
            "You cannot reference measurement conditions from another organisation.",
        )
    if linked_observation.material_profile_id != profile_id:
        raise ValidationError(
            "invalid_measurement_condition",
            "Measurement condition belongs to a different material profile.",
        )


def _validate_measurement_basis(value: str | None) -> None:
    if value is None:
        return
    if value not in {"dry", "wet", "as-received", "other"}:
        raise ValidationError(
            "invalid_measurement_basis",
            "Measurement basis must be one of: dry, wet, as-received, other.",
        )


def _validate_finite_numbers(
    numeric_value: float | None, normalised_value: float | None
) -> None:
    for field_name, value in (
        ("numeric_value", numeric_value),
        ("normalised_value", normalised_value),
    ):
        if value is not None and not math.isfinite(float(value)):
            raise ValidationError(
                "invalid_numeric_value",
                f"'{field_name}' must be a finite number.",
            )


# ── Reference Ontology Endpoints ───────────────────────────────────────────


def _serialize_concept(concept: MaterialConcept) -> MaterialConceptRead:
    return MaterialConceptRead(
        id=str(concept.id),
        canonical_code=concept.canonical_code,
        preferred_name=concept.preferred_name,
        description=concept.description,
        material_type=concept.material_type,
        resource_classification=concept.resource_classification,
        physical_form=concept.physical_form,
        canonical_unit_category=concept.canonical_unit_category,
        ontology_version=concept.ontology_version,
        lifecycle_status=concept.lifecycle_status,
        created_at=_iso(concept.created_at) or "",
        updated_at=_iso(concept.updated_at) or "",
    )


def _serialize_property_definition(
    definition: PropertyDefinition,
) -> PropertyDefinitionRead:
    return PropertyDefinitionRead(
        id=str(definition.id),
        property_code=definition.property_code,
        preferred_name=definition.preferred_name,
        description=definition.description,
        property_category=definition.property_category,
        data_type=definition.data_type,
        canonical_unit=definition.canonical_unit,
        measurement_dimension=definition.measurement_dimension,
        measurement_method=definition.measurement_method,
        is_quantitative=bool(definition.is_quantitative),
        is_condition_dependent=bool(definition.is_condition_dependent),
        is_identity_defining=bool(definition.is_identity_defining),
        applicable_material_types=list(definition.applicable_material_types or []),
        valid_measurement_units=(
            list(definition.valid_measurement_units)
            if definition.valid_measurement_units is not None
            else None
        ),
        min_value=definition.min_value,
        max_value=definition.max_value,
        ontology_version=definition.ontology_version,
        created_at=_iso(definition.created_at) or "",
        updated_at=_iso(definition.updated_at) or "",
    )


@router.get(
    "/material-concepts",
    response_model=list[MaterialConceptRead],
    summary="List canonical material concepts",
)
def list_material_concepts(
    current_user: CurrentUser,
    session: DbSession,
    search: str | None = None,
    limit: int = 100,
) -> list[MaterialConceptRead]:
    stmt = (
        select(MaterialConcept)
        .where(
            (MaterialConcept.organisation_id.is_(None))
            | (MaterialConcept.organisation_id == current_user.organisation_id)
        )
        .order_by(MaterialConcept.preferred_name.asc())
    )
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            MaterialConcept.preferred_name.ilike(pattern)
            | MaterialConcept.canonical_code.ilike(pattern)
        )
    stmt = stmt.limit(max(1, min(limit, 500)))
    concepts = list(session.scalars(stmt).all())
    return [_serialize_concept(concept) for concept in concepts]


@router.post(
    "/material-concepts",
    response_model=MaterialConceptRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a canonical material concept",
)
def create_material_concept(
    payload: MaterialConceptCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialConceptRead:
    _require_write_role(current_user)
    canonical_code = payload.canonical_code.strip()
    preferred_name = payload.preferred_name.strip()
    if not canonical_code or not preferred_name:
        raise ValidationError(
            "invalid_material_concept",
            "Canonical code and preferred name must not be blank.",
        )
    existing = session.scalar(
        select(MaterialConcept).where(MaterialConcept.canonical_code == canonical_code)
    )
    if existing is not None:
        raise AppError(
            status_code=409,
            code="material_concept_exists",
            message="A material concept with this canonical code already exists.",
        )
    concept = MaterialConcept(
        canonical_code=canonical_code,
        preferred_name=preferred_name,
        description=payload.description,
        material_type=payload.material_type,
        resource_classification=payload.resource_classification,
        physical_form=payload.physical_form,
        canonical_unit_category=payload.canonical_unit_category,
        ontology_version=payload.ontology_version,
        lifecycle_status=payload.lifecycle_status,
    )
    session.add(concept)
    session.flush()
    session.commit()
    session.refresh(concept)
    return _serialize_concept(concept)


@router.get(
    "/property-definitions",
    response_model=list[PropertyDefinitionRead],
    summary="List material property definitions",
)
def list_property_definitions(
    current_user: CurrentUser,
    session: DbSession,
    search: str | None = None,
    limit: int = 200,
) -> list[PropertyDefinitionRead]:
    stmt = (
        select(PropertyDefinition)
        .where(
            (PropertyDefinition.organisation_id.is_(None))
            | (PropertyDefinition.organisation_id == current_user.organisation_id)
        )
        .order_by(PropertyDefinition.preferred_name.asc())
    )
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            PropertyDefinition.preferred_name.ilike(pattern)
            | PropertyDefinition.property_code.ilike(pattern)
        )
    stmt = stmt.limit(max(1, min(limit, 500)))
    definitions = list(session.scalars(stmt).all())
    return [_serialize_property_definition(d) for d in definitions]


@router.post(
    "/property-definitions",
    response_model=PropertyDefinitionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a material property definition",
)
def create_property_definition(
    payload: PropertyDefinitionCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> PropertyDefinitionRead:
    _require_write_role(current_user)
    property_code = payload.property_code.strip()
    preferred_name = payload.preferred_name.strip()
    if not property_code or not preferred_name:
        raise ValidationError(
            "invalid_property_definition",
            "Property code and preferred name must not be blank.",
        )
    existing = session.scalar(
        select(PropertyDefinition).where(
            PropertyDefinition.property_code == property_code
        )
    )
    if existing is not None:
        raise AppError(
            status_code=409,
            code="property_definition_exists",
            message="A property definition with this property code already exists.",
        )
    definition = PropertyDefinition(
        property_code=property_code,
        preferred_name=preferred_name,
        description=payload.description,
        property_category=payload.property_category,
        data_type=payload.data_type,
        canonical_unit=payload.canonical_unit,
        measurement_dimension=payload.measurement_dimension,
        measurement_method=payload.measurement_method,
        is_quantitative=payload.is_quantitative,
        is_condition_dependent=payload.is_condition_dependent,
        is_identity_defining=payload.is_identity_defining,
        applicable_material_types=payload.applicable_material_types,
        valid_measurement_units=payload.valid_measurement_units,
        min_value=payload.min_value,
        max_value=payload.max_value,
        ontology_version=payload.ontology_version,
        organisation_id=current_user.organisation_id,
    )
    session.add(definition)
    session.flush()
    session.commit()
    session.refresh(definition)
    return _serialize_property_definition(definition)


# ── Material Profile Endpoints ─────────────────────────────────────────────


@router.post(
    "/profiles",
    response_model=MaterialProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a material profile",
)
def create_material_profile(
    payload: MaterialProfileCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialProfileRead:
    """Create a new material profile."""
    _require_write_role(current_user)
    service = MaterialIntelligenceService(session)

    profile_name = payload.profile_name.strip()
    if not profile_name:
        raise ValidationError("invalid_profile_name", "Profile name must not be blank.")

    if session.get(MaterialConcept, payload.material_concept_id) is None:
        raise NotFoundError("material_concept_not_found", "Material concept not found.")

    if payload.profile_type == "GLOBAL_REFERENCE":
        _require_viewer_role_for_global(current_user, "GLOBAL_REFERENCE")

    org_id: uuid.UUID | None
    if payload.organisation_id is not None:
        if payload.organisation_id != current_user.organisation_id:
            raise ForbiddenError(
                "cross_tenant_access",
                "You cannot create a profile for another organisation.",
            )
        org_id = payload.organisation_id
    elif payload.profile_type == "GLOBAL_REFERENCE":
        org_id = None
    else:
        org_id = current_user.organisation_id

    profile = service.create_profile(
        material_concept_id=payload.material_concept_id,
        profile_type=payload.profile_type,
        profile_name=profile_name,
        description=payload.description,
        geographic_scope=payload.geographic_scope,
        industrial_sector=payload.industrial_sector,
        facility_reference=payload.facility_reference,
        source_classification=payload.source_classification,
        organisation_id=org_id,
        profile_status=payload.profile_status.value,
    )
    return _serialize_profile(profile, 0)


@router.get(
    "/profiles",
    response_model=MaterialProfileListResponse,
    summary="List material profiles",
)
def list_material_profiles(
    current_user: CurrentUser,
    session: DbSession,
    profile_type: str | None = None,
    organisation_id: uuid.UUID | None = None,
    material_concept_id: uuid.UUID | None = None,
    page: int = 1,
    page_size: int = 50,
) -> MaterialProfileListResponse:
    """List material profiles visible to the caller, with filters and pagination."""
    service = MaterialIntelligenceService(session)
    page = max(1, page)
    page_size = max(1, min(page_size, 200))

    if organisation_id is not None and organisation_id != current_user.organisation_id:
        raise ForbiddenError(
            "cross_tenant_access",
            "You do not have access to another organisation's profiles.",
        )

    profiles, total, counts = service.list_profiles(
        organisation_id=current_user.organisation_id,
        profile_type=profile_type,
        material_concept_id=material_concept_id,
        filter_organisation_id=organisation_id,
        page=page,
        page_size=page_size,
    )
    total_pages = math.ceil(total / page_size) if total > 0 and page_size > 0 else 0
    items = [
        MaterialProfileSummary(
            id=str(p.id),
            material_concept_id=str(p.material_concept_id),
            profile_type=p.profile_type,
            profile_name=p.profile_name,
            profile_status=p.profile_status,
            organisation_id=str(p.organisation_id) if p.organisation_id else None,
            observation_count=counts.get(p.id, 0),
        )
        for p in profiles
    ]
    return MaterialProfileListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/profiles/{profile_id}",
    response_model=MaterialProfileRead,
    summary="Get a material profile by ID",
)
def get_material_profile(
    profile_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialProfileRead:
    """Get a material profile by ID."""
    service = MaterialIntelligenceService(session)
    profile = _get_profile_or_404(service, profile_id)
    _ensure_profile_read_access(profile, current_user)
    return _serialize_profile(profile, service.get_observation_count(profile_id))


@router.patch(
    "/profiles/{profile_id}",
    response_model=MaterialProfileRead,
    summary="Update a material profile",
)
def update_material_profile(
    profile_id: uuid.UUID,
    payload: MaterialProfileUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialProfileRead:
    """Update editable fields of a material profile."""
    service = MaterialIntelligenceService(session)
    profile = _get_profile_or_404(service, profile_id)
    _ensure_profile_write_access(profile, current_user)

    updates = payload.model_dump(exclude_unset=True)
    if "profile_name" in updates:
        name = updates["profile_name"]
        if name is None or not str(name).strip():
            raise ValidationError(
                "invalid_profile_name", "Profile name must not be blank."
            )
        updates["profile_name"] = str(name).strip()
    if "profile_status" in updates and updates["profile_status"] is not None:
        updates["profile_status"] = updates["profile_status"].value

    if updates:
        profile = service.update_profile(profile, **updates)
    return _serialize_profile(profile, service.get_observation_count(profile_id))


@router.get(
    "/profiles/{profile_id}/statistics",
    summary="Get variability statistics for a profile",
)
def get_profile_statistics(
    profile_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    status_filter: str | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    organisation_id: uuid.UUID | None = None,
    facility_reference: str | None = None,
    measurement_basis: str | None = None,
    property_definition_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Get variability statistics for a material profile's observations."""
    service = MaterialIntelligenceService(session)
    profile = _get_profile_or_404(service, profile_id)
    _ensure_profile_read_access(profile, current_user)

    effective_status = status_filter or status
    return service.get_statistics(
        profile_id,
        status=effective_status,
        start_date=_parse_dt(start_date, "start_date"),
        end_date=_parse_dt(end_date, "end_date"),
        organisation_id=organisation_id,
        facility_reference=facility_reference,
        measurement_basis=measurement_basis,
        property_definition_id=property_definition_id,
    )


@router.get(
    "/profiles/{profile_id}/completeness",
    summary="Get profile completeness assessment",
)
def get_profile_completeness(
    profile_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> dict[str, Any]:
    """Get profile completeness assessment."""
    service = MaterialIntelligenceService(session)
    profile = _get_profile_or_404(service, profile_id)
    _ensure_profile_read_access(profile, current_user)
    return service.get_completeness(profile_id)


# ── Pending evidence review count ────────────────────────────────────────


@router.get(
    "/observations/pending-review-count",
    summary="Count pending evidence reviews for the caller's organisation",
)
def pending_review_count(
    current_user: CurrentUser,
    session: DbSession,
) -> dict[str, int]:
    """Count observations awaiting review (UNVERIFIED or PENDING_REVIEW)
    across all profiles in the caller's organisation."""
    service = MaterialIntelligenceService(session)
    count = service.count_pending_reviews(current_user.organisation_id)
    return {"pending_review_count": count}


# ── Material Property Observation Endpoints ────────────────────────────────


@router.post(
    "/profiles/{profile_id}/observations",
    response_model=MaterialPropertyObservationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a material property observation",
)
def create_observation(
    profile_id: uuid.UUID,
    payload: MaterialPropertyObservationCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialPropertyObservationRead:
    """Create a new material property observation for a profile."""
    service = MaterialIntelligenceService(session)
    profile = _get_profile_or_404(service, profile_id)
    _ensure_profile_write_access(profile, current_user)
    target_concept = session.get(MaterialConcept, payload.material_concept_id)
    if target_concept is None:
        raise NotFoundError("material_concept_not_found", "Material concept not found.")
    if (
        target_concept.organisation_id is not None
        and target_concept.organisation_id != current_user.organisation_id
    ):
        raise ForbiddenError(
            "cross_tenant_access",
            "You cannot create an observation for a material concept belonging to another organisation.",
        )
    if session.get(PropertyDefinition, payload.property_definition_id) is None:
        raise NotFoundError(
            "property_definition_not_found", "Property definition not found."
        )

    if (
        payload.organisation_id is not None
        and payload.organisation_id != current_user.organisation_id
    ):
        raise ForbiddenError(
            "cross_tenant_access",
            "You cannot create an observation for another organisation.",
        )
    org_id = payload.organisation_id or current_user.organisation_id
    _validate_provenance_links(
        session,
        org_id,
        payload.evidence_record_id,
        payload.extraction_version_id,
    )
    _validate_measurement_basis(payload.measurement_basis)
    _validate_finite_numbers(payload.numeric_value, payload.normalised_value)
    if not payload.raw_value.strip():
        raise ValidationError("invalid_raw_value", "Raw value must not be blank.")
    _validate_measurement_condition_reference(
        session,
        payload.measurement_condition_id,
        organisation_id=org_id,
        profile_id=profile_id,
    )

    sample_date = _parse_dt(payload.sample_date, "sample_date")
    measurement_date = _parse_dt(payload.measurement_date, "measurement_date")
    observed_at = _parse_dt(payload.observed_at, "observed_at")

    observation = service.create_observation(
        material_profile_id=profile_id,
        material_concept_id=payload.material_concept_id,
        property_definition_id=payload.property_definition_id,
        property_name=payload.property_name,
        canonical_property=payload.canonical_property,
        raw_value=payload.raw_value,
        numeric_value=payload.numeric_value,
        text_value=payload.text_value,
        boolean_value=payload.boolean_value,
        raw_unit=payload.raw_unit,
        canonical_unit=payload.canonical_unit,
        normalised_value=payload.normalised_value,
        measurement_basis=payload.measurement_basis,
        measurement_method=payload.measurement_method,
        test_standard=payload.test_standard,
        sample_identifier=payload.sample_identifier,
        sample_date=sample_date,
        measurement_date=measurement_date,
        observed_at=observed_at,
        source_type=payload.source_type,
        evidence_record_id=payload.evidence_record_id,
        extraction_version_id=payload.extraction_version_id,
        organisation_id=org_id,
        facility_reference=payload.facility_reference,
        observation_status=payload.observation_status.value,
        confidence_score=payload.confidence_score,
        measurement_condition_id=payload.measurement_condition_id,
    )
    return _serialize_observation(observation, session)


@router.get(
    "/profiles/{profile_id}/observations",
    response_model=list[MaterialPropertyObservationRead],
    summary="List observations for a profile",
)
def list_observations(
    profile_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    status: ObservationStatus | None = None,
) -> list[MaterialPropertyObservationRead]:
    """List observations for a material profile."""
    service = MaterialIntelligenceService(session)
    profile = _get_profile_or_404(service, profile_id)
    _ensure_profile_read_access(profile, current_user)

    observations = service.get_observations_by_profile(profile_id)
    if status is not None:
        if status == ObservationStatus.SUPERSEDED:
            observations = [o for o in observations if o.is_superseded]
        else:
            observations = [
                o for o in observations if o.observation_status == status.value
            ]
    return [_serialize_observation(o, session) for o in observations]


@router.post(
    "/observations/compare",
    summary="Compare two observations for comparability",
)
def compare_observations(
    payload: CompareObservationsRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> dict[str, Any]:
    """Compare two observations for property comparability."""
    service = MaterialIntelligenceService(session)

    id_a = payload.obs_a_id or payload.observation_id_a
    id_b = payload.obs_b_id or payload.observation_id_b
    if id_a is None or id_b is None:
        raise ValidationError(
            "missing_observation_ids",
            "Both observation IDs are required for comparison.",
        )

    obs_a = _get_observation_or_404(service, id_a)
    obs_b = _get_observation_or_404(service, id_b)
    _observation_access(service, obs_a, current_user)
    _observation_access(service, obs_b, current_user)

    context = ComparisonContext(
        allow_unit_conversion=payload.allow_unit_conversion,
        require_same_basis=payload.require_same_basis,
        allow_different_conditions=payload.allow_different_conditions,
        minimum_confidence=payload.minimum_confidence,
    )
    comparison = service.compare_observations(id_a, id_b, context=context)

    return {
        "observation_id_a": str(obs_a.id),
        "observation_id_b": str(obs_b.id),
        "obs_a_id": str(obs_a.id),
        "obs_b_id": str(obs_b.id),
        "result": comparison.result.name,
        "reason": comparison.reason,
        "property_a": comparison.property_a,
        "property_b": comparison.property_b,
        "unit_a": comparison.unit_a,
        "unit_b": comparison.unit_b,
        "dimension_compat": comparison.dimension_compat.name,
        "dimension_compatibility": comparison.dimension_compat.value,
        "conversion_factor": comparison.conversion_factor,
        "conditions_match": comparison.conditions_match,
        "notes": comparison.notes,
    }


@router.get(
    "/observations/{observation_id}",
    response_model=MaterialPropertyObservationRead,
    summary="Get an observation by ID",
)
def get_observation(
    observation_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> MaterialPropertyObservationRead:
    """Get a material property observation by ID."""
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    _observation_access(service, observation, current_user)
    return _serialize_observation(observation, session)


@router.post(
    "/observations/{observation_id}/validate",
    summary="Validate a property observation against its property definition",
)
def validate_observation(
    observation_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> dict[str, Any]:
    """Return the property-specific validation outcome and reliability category."""
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    _observation_access(service, observation, current_user)
    definition = session.get(PropertyDefinition, observation.property_definition_id)
    result = validate_property_observation(definition, observation)
    return {
        "observation_id": str(observation.id),
        **result.as_dict(),
        "property_definition_id": str(observation.property_definition_id),
        "note": (
            "Validation flags structural issues and anomalies against the registered "
            "property definition; it does not invent universal scientific thresholds."
        ),
    }


class ReviewObservationRequest(BaseModel):
    """Optional JSON body for reviewing an observation."""

    model_config = ConfigDict(extra="ignore")

    confirmed: bool | None = None
    review_notes: str | None = None
    action: str | None = None


@router.post(
    "/observations/{observation_id}/review",
    summary="Review an observation",
)
@router.patch(
    "/observations/{observation_id}/review",
    summary="Review an observation",
)
def review_observation(
    observation_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    payload: ReviewObservationRequest | None = None,
    confirmed: bool | None = None,
    review_notes: str | None = None,
) -> MaterialPropertyObservationRead:
    """Review and update the status of an observation.

    With no ``confirmed`` parameter the observation advances through the
    review workflow: UNVERIFIED -> PENDING_REVIEW -> VERIFIED.
    With ``confirmed=true`` it is marked VERIFIED; with ``confirmed=false``
    it is marked REJECTED. Both query parameters and an optional JSON body
    are accepted for contract tolerance.
    """
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    profile = _observation_access(service, observation, current_user)
    if profile is not None:
        _ensure_profile_write_access(profile, current_user)

    effective_confirmed = confirmed
    if effective_confirmed is None and payload is not None:
        effective_confirmed = payload.confirmed
    effective_notes = review_notes
    if effective_notes is None and payload is not None:
        effective_notes = payload.review_notes

    action = (payload.action or "").strip().lower() if payload is not None else ""
    if effective_confirmed is True or action in {"verify", "approve", "confirmed"}:
        new_status = ObservationStatus.VERIFIED.value
    elif effective_confirmed is False or action in {"reject", "rejected"}:
        new_status = ObservationStatus.REJECTED.value
    elif action in {
        "submit",
        "submit_for_review",
        "pending_review",
        "reopen",
        "reopen_review",
    }:
        new_status = ObservationStatus.PENDING_REVIEW.value
    else:
        current = observation.observation_status
        if current == ObservationStatus.UNVERIFIED.value:
            new_status = ObservationStatus.PENDING_REVIEW.value
        elif current == ObservationStatus.PENDING_REVIEW.value:
            new_status = ObservationStatus.VERIFIED.value
        elif current == ObservationStatus.REJECTED.value:
            new_status = ObservationStatus.PENDING_REVIEW.value
        else:
            new_status = current

    previous_status = observation.observation_status
    service.update_observation(observation, observation_status=new_status)
    # Persist the review event in the append-only observation_reviews table.
    session.execute(
        text(
            "INSERT INTO observation_reviews "
            "(id, observation_id, organisation_id, reviewer_id, review_action, review_notes) "
            "VALUES (:id, :observation_id, :organisation_id, :reviewer_id, :review_action, :review_notes)"
        ),
        {
            "id": uuid.uuid4(),
            "observation_id": observation.id,
            "organisation_id": observation.organisation_id,
            "reviewer_id": current_user.id,
            "review_action": new_status
            if previous_status == new_status
            else f"{previous_status}_TO_{new_status}",
            "review_notes": effective_notes,
        },
    )
    from app.core.realtime import emit_outbox_and_realtime

    emit_outbox_and_realtime(
        session,
        organisation_id=current_user.organisation_id,
        event_type="observation.reviewed",
        aggregate_type="material_property_observation",
        aggregate_id=observation.id,
        payload={
            "observation_id": str(observation.id),
            "profile_id": str(observation.material_profile_id),
            "previous_status": previous_status,
            "new_status": new_status,
        },
    )
    emit_outbox_and_realtime(
        session,
        organisation_id=current_user.organisation_id,
        event_type="material.profile.updated",
        aggregate_type="material_profile",
        aggregate_id=observation.material_profile_id,
        payload={
            "profile_id": str(observation.material_profile_id),
            "observation_id": str(observation.id),
            "new_status": new_status,
        },
    )
    session.commit()
    return _serialize_observation(observation, session)


@router.post(
    "/observations/{observation_id}/supersede",
    summary="Supersede an observation",
)
def supersede_observation(
    observation_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
    payload: SupersedeObservationRequest | None = None,
) -> MaterialPropertyObservationRead:
    """Supersede an observation, preserving history via an audit version.

    The original observation's raw values and review status are preserved;
    it is flagged as superseded and a new immutable version is written.
    """
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    profile = _observation_access(service, observation, current_user)
    if profile is not None:
        _ensure_profile_write_access(profile, current_user)
    profile_id = observation.material_profile_id

    correction_reason = (
        payload.correction_reason
        if payload is not None and payload.correction_reason
        else "Observation superseded"
    )

    replacement: MaterialPropertyObservation | None = None
    if payload is not None and payload.new_observation_data:
        from pydantic import ValidationError as PydanticValidationError

        merged: dict[str, Any] = {
            "material_profile_id": str(observation.material_profile_id),
            "material_concept_id": str(observation.material_concept_id),
            "property_definition_id": str(observation.property_definition_id),
            "property_name": observation.property_name,
            "canonical_property": observation.canonical_property,
            "raw_value": observation.raw_value,
            "numeric_value": observation.numeric_value,
            "text_value": observation.text_value,
            "boolean_value": observation.boolean_value,
            "raw_unit": observation.raw_unit,
            "canonical_unit": observation.canonical_unit,
            "normalised_value": observation.normalised_value,
            "measurement_basis": observation.measurement_basis,
            "measurement_method": observation.measurement_method,
            "test_standard": observation.test_standard,
            "sample_identifier": observation.sample_identifier,
            "sample_date": _iso(observation.sample_date),
            "measurement_date": _iso(observation.measurement_date),
            "observed_at": _iso(observation.observed_at),
            "source_type": observation.source_type,
            "evidence_record_id": (
                str(observation.evidence_record_id)
                if observation.evidence_record_id
                else None
            ),
            "extraction_version_id": (
                str(observation.extraction_version_id)
                if observation.extraction_version_id
                else None
            ),
            "organisation_id": str(current_user.organisation_id),
            "facility_reference": observation.facility_reference,
            "observation_status": observation.observation_status,
            "confidence_score": observation.confidence_score,
            "measurement_condition_id": (
                str(observation.measurement_condition_id)
                if observation.measurement_condition_id
                else None
            ),
        }
        merged.update(payload.new_observation_data)
        # Never allow a supersession to move an observation across profile or tenant.
        merged["material_profile_id"] = str(profile_id)
        merged["organisation_id"] = str(current_user.organisation_id)
        try:
            replacement_payload = MaterialPropertyObservationCreate.model_validate(
                merged
            )
        except PydanticValidationError as exc:
            raise ValidationError(
                "invalid_observation_data",
                "Replacement observation data is invalid.",
            ) from exc

        if (
            session.get(MaterialConcept, replacement_payload.material_concept_id)
            is None
        ):
            raise NotFoundError(
                "material_concept_not_found", "Material concept not found."
            )
        if (
            session.get(PropertyDefinition, replacement_payload.property_definition_id)
            is None
        ):
            raise NotFoundError(
                "property_definition_not_found", "Property definition not found."
            )
        _validate_provenance_links(
            session,
            current_user.organisation_id,
            replacement_payload.evidence_record_id,
            replacement_payload.extraction_version_id,
        )
        _validate_measurement_basis(replacement_payload.measurement_basis)
        _validate_finite_numbers(
            replacement_payload.numeric_value,
            replacement_payload.normalised_value,
        )
        if not replacement_payload.raw_value.strip():
            raise ValidationError("invalid_raw_value", "Raw value must not be blank.")
        _validate_measurement_condition_reference(
            session,
            replacement_payload.measurement_condition_id,
            organisation_id=current_user.organisation_id,
            profile_id=profile_id,
        )

        replacement = service.create_observation(
            material_profile_id=profile_id,
            material_concept_id=replacement_payload.material_concept_id,
            property_definition_id=replacement_payload.property_definition_id,
            property_name=replacement_payload.property_name,
            canonical_property=replacement_payload.canonical_property,
            raw_value=replacement_payload.raw_value,
            numeric_value=replacement_payload.numeric_value,
            text_value=replacement_payload.text_value,
            boolean_value=replacement_payload.boolean_value,
            raw_unit=replacement_payload.raw_unit,
            canonical_unit=replacement_payload.canonical_unit,
            normalised_value=replacement_payload.normalised_value,
            measurement_basis=replacement_payload.measurement_basis,
            measurement_method=replacement_payload.measurement_method,
            test_standard=replacement_payload.test_standard,
            sample_identifier=replacement_payload.sample_identifier,
            sample_date=_parse_dt(replacement_payload.sample_date, "sample_date"),
            measurement_date=_parse_dt(
                replacement_payload.measurement_date, "measurement_date"
            ),
            observed_at=_parse_dt(replacement_payload.observed_at, "observed_at"),
            source_type=replacement_payload.source_type,
            evidence_record_id=replacement_payload.evidence_record_id,
            extraction_version_id=replacement_payload.extraction_version_id,
            organisation_id=current_user.organisation_id,
            facility_reference=replacement_payload.facility_reference,
            observation_status=replacement_payload.observation_status.value,
            confidence_score=replacement_payload.confidence_score,
            measurement_condition_id=replacement_payload.measurement_condition_id,
        )

    observation, _version = service.supersede_observation(
        observation,
        correction_reason=correction_reason,
        corrected_by_user_id=current_user.id,
    )
    if replacement is not None:
        return _serialize_observation(replacement, session)
    return _serialize_observation(observation, session)


@router.get(
    "/observations/{observation_id}/versions",
    response_model=list[ObservationVersionRead],
    summary="List observation audit versions",
)
def list_observation_versions(
    observation_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> list[ObservationVersionRead]:
    """List the immutable version history for an observation."""
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    _observation_access(service, observation, current_user)
    versions = service.get_observation_versions(observation_id)
    return [_serialize_version(v) for v in versions]


@router.post(
    "/observations/{observation_id}/conditions",
    response_model=MeasurementConditionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create measurement conditions for an observation",
)
def create_measurement_condition(
    observation_id: uuid.UUID,
    payload: MeasurementConditionCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> MeasurementConditionRead:
    """Attach measurement conditions to an observation."""
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    profile = _observation_access(service, observation, current_user)
    if profile is not None:
        _ensure_profile_write_access(profile, current_user)

    condition = MeasurementCondition(
        id=uuid.uuid4(),
        material_property_observation_id=observation.id,
        **payload.model_dump(),
    )
    session.add(condition)
    session.flush()
    observation.measurement_condition_id = condition.id
    session.flush()
    session.commit()
    return _serialize_condition(condition)


@router.get(
    "/observations/{observation_id}/conditions",
    response_model=MeasurementConditionRead,
    summary="Get measurement conditions for an observation",
)
def get_measurement_condition(
    observation_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> MeasurementConditionRead:
    """Get measurement conditions attached to an observation."""
    service = MaterialIntelligenceService(session)
    observation = _get_observation_or_404(service, observation_id)
    _observation_access(service, observation, current_user)
    condition = None
    if observation.measurement_condition_id is not None:
        condition = session.get(
            MeasurementCondition, observation.measurement_condition_id
        )
    if condition is None:
        raise NotFoundError(
            "measurement_condition_not_found",
            "No measurement conditions recorded for this observation.",
        )
    return _serialize_condition(condition)
