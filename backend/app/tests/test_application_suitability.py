"""Tests for Batch 03 Prompt 03: material-application compatibility & suitability engine.

Covers industrial applications, technical requirements, and evidence-based
suitability assessments, including organisation isolation and RBAC.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.property_definition import PropertyDefinition
from app.models.user import UserRole
from app.db.tenant import set_tenant_context


def _register_and_login(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    *,
    email: str,
    organisation_name: str,
    full_name: str = "Test User",
) -> dict[str, Any]:
    org_resp = register_organisation(
        email=email, full_name=full_name, organisation_name=organisation_name
    )
    user = org_resp["user"]
    login_resp = login(user["email"])
    token = login_resp["access_token"]
    return {
        "user": user,
        "organisation_id": user["organisation_id"],
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


def _make_concept_and_profile(
    db_session: Session,
    organisation_id: str | UUID,
    *,
    concept_code: str = "MAT-TEST-01",
    concept_name: str = "Test Material",
    profile_name: str = "Test Profile",
    profile_type: str = "ORGANISATION",
) -> tuple[MaterialConcept, MaterialProfile]:
    org_id = UUID(str(organisation_id))
    set_tenant_context(db_session, org_id)
    concept = MaterialConcept(
        canonical_code=concept_code,
        preferred_name=concept_name,
        material_type="waste",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.flush()

    profile = MaterialProfile(
        material_concept_id=concept.id,
        profile_type=profile_type,
        profile_name=profile_name,
        organisation_id=org_id,
        profile_status="ACTIVE",
    )
    db_session.add(profile)
    db_session.flush()
    return concept, profile


def _make_observation(
    db_session: Session,
    profile: MaterialProfile,
    concept: MaterialConcept,
    property_def: PropertyDefinition,
    *,
    property_name: str = "Silicon Dioxide",
    raw_value: str = "60.0",
    numeric_value: float = 60.0,
    unit: str = "percentage",
    observation_status: str = "VERIFIED",
    confidence_score: float = 0.95,
) -> MaterialPropertyObservation:
    set_tenant_context(db_session, profile.organisation_id)
    obs = MaterialPropertyObservation(
        material_profile_id=profile.id,
        material_concept_id=concept.id,
        property_definition_id=property_def.id,
        property_name=property_name,
        canonical_property=property_name,
        raw_value=raw_value,
        numeric_value=numeric_value,
        canonical_unit=unit,
        normalised_value=numeric_value,
        observation_status=observation_status,
        confidence_score=confidence_score,
        observed_at=datetime.now(UTC),
        organisation_id=profile.organisation_id,
    )
    db_session.add(obs)
    db_session.flush()
    return obs


# ── Application CRUD ──────────────────────────────────────────────────────


def test_create_application(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """An ADMIN can create an industrial application."""
    ws = material_workspace()
    response = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "CEMENT-SCM",
            "preferred_name": "Cement - Supplementary Cementitious Material",
            "description": "Use as SCM in cement production.",
            "industrial_sector": "Construction",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["application_code"] == "CEMENT-SCM"
    assert data["preferred_name"] == "Cement - Supplementary Cementitious Material"
    assert data["scope"] == "ORGANISATION"
    assert data["is_active"] is True


def test_create_global_application_requires_admin(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Only ADMIN users can create GLOBAL applications."""
    ws = material_workspace(role=UserRole.VIEWER)
    response = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "GLOBAL-CEMENT",
            "preferred_name": "Global Cement Use",
            "scope": "GLOBAL",
        },
        headers=ws["headers"],
    )
    assert response.status_code == 403, response.text


def test_list_applications_returns_global_and_org_scoped(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Listing returns GLOBAL apps plus the caller's ORGANISATION apps."""
    ws = material_workspace()
    # Create an org-scoped app
    client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "ORG-APP-1",
            "preferred_name": "Org App One",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )

    response = client.get(
        "/api/v1/material-intelligence/applications",
        headers=ws["headers"],
    )
    assert response.status_code == 200, response.text
    data = response.json()
    codes = {item["application_code"] for item in data}
    assert "ORG-APP-1" in codes


def test_application_organisation_isolation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Organisation-scoped apps are invisible to other organisations."""
    ws_a = material_workspace(email="app_iso_a@example.com")
    ws_b = material_workspace(email="app_iso_b@example.com")

    create_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "ISO-APP-A",
            "preferred_name": "Org A App",
            "scope": "ORGANISATION",
        },
        headers=ws_a["headers"],
    )
    assert create_resp.status_code == 201, create_resp.text
    app_id = create_resp.json()["id"]

    # Org B cannot read Org A's app
    get_resp = client.get(
        f"/api/v1/material-intelligence/applications/{app_id}",
        headers=ws_b["headers"],
    )
    assert get_resp.status_code in (403, 404), get_resp.text

    # Org B's list does not include Org A's app
    list_resp = client.get(
        "/api/v1/material-intelligence/applications",
        headers=ws_b["headers"],
    )
    assert list_resp.status_code == 200
    codes = {item["application_code"] for item in list_resp.json()}
    assert "ISO-APP-A" not in codes


# ── Requirement CRUD ─────────────────────────────────────────────────────


def test_create_requirement_for_application(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """An org member can add technical requirements to their application."""
    ws = material_workspace()
    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "REQ-APP",
            "preferred_name": "Requirement Test App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]
    definition = property_definition_factory()

    response = client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-SIO2",
            "preferred_name": "Silicon Dioxide Content",
            "description": "SiO2 percentage in the material.",
            "requirement_type": "CHEMICAL_COMPOSITION",
            "property_definition_id": str(definition.id),
            "min_value": 50.0,
            "max_value": 70.0,
            "is_mandatory": True,
            "test_method": "XRF",
            "test_standard": "ASTM C618",
            "measurement_basis": "dry",
        },
        headers=ws["headers"],
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["requirement_code"] == "REQ-SIO2"
    assert data["min_value"] == 50.0
    assert data["max_value"] == 70.0


def test_list_requirements_for_application(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Listing requirements returns all requirements for an application."""
    ws = material_workspace()
    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "REQ-LIST",
            "preferred_name": "Requirement List App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-1",
            "preferred_name": "Requirement One",
            "requirement_type": "CHEMICAL_COMPOSITION",
        },
        headers=ws["headers"],
    )
    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-2",
            "preferred_name": "Requirement Two",
            "requirement_type": "MOISTURE",
        },
        headers=ws["headers"],
    )

    response = client.get(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        headers=ws["headers"],
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data) == 2
    codes = {item["requirement_code"] for item in data}
    assert codes == {"REQ-1", "REQ-2"}


# ── Suitability Assessment ──────────────────────────────────────────────


def test_evaluate_satisfied_requirement(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """When a material observation satisfies a requirement's min/max bounds,
    the outcome is SATISFIED."""
    ws = material_workspace()
    concept, profile = _make_concept_and_profile(
        db_session, ws["organisation_id"], concept_code="MAT-SAT-01"
    )
    definition = property_definition_factory(
        property_code="PROP-SIO2",
        preferred_name="Silicon Dioxide",
        canonical_unit="percentage",
    )
    definition.min_value = 50.0
    definition.max_value = 70.0
    db_session.flush()
    # Observation value 60.0 is within [50, 70] -> SATISFIED
    _make_observation(
        db_session,
        profile,
        concept,
        definition,
        property_name="Silicon Dioxide",
        numeric_value=60.0,
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "SAT-APP",
            "preferred_name": "Satisfied App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    # Create requirement
    req_resp = client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-SAT-SIO2",
            "preferred_name": "Silicon Dioxide Content",
            "description": "SiO2 content requirement.",
            "requirement_type": "CHEMICAL_COMPOSITION",
            "property_definition_id": str(definition.id),
            "min_value": 50.0,
            "max_value": 70.0,
            "is_mandatory": True,
        },
        headers=ws["headers"],
    )
    req_id = req_resp.json()["id"]

    # Evaluate suitability
    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    data = eval_resp.json()
    assessment = data["assessment"]
    assert assessment["overall_outcome"] == "SATISFIED"
    assert assessment["overall_score"] == 100.0

    req_assessments = data["requirement_assessments"]
    assert len(req_assessments) == 1
    assert req_assessments[0]["outcome"] == "SATISFIED"
    assert req_assessments[0]["requirement_id"] == req_id


def test_evaluate_not_satisfied_requirement(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """When a material observation fails a requirement's min/max bounds,
    the outcome is NOT_SATISFIED."""
    ws = material_workspace()
    concept, profile = _make_concept_and_profile(
        db_session, ws["organisation_id"], concept_code="MAT-NSAT-01"
    )
    definition = property_definition_factory(
        property_code="PROP-MOIST",
        preferred_name="Moisture",
        canonical_unit="percentage",
    )
    definition.min_value = 0.0
    definition.max_value = 5.0
    db_session.flush()
    # Observation value 12.0 > max 5.0 -> NOT_SATISFIED
    _make_observation(
        db_session,
        profile,
        concept,
        definition,
        property_name="Moisture",
        numeric_value=12.0,
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "NSAT-APP",
            "preferred_name": "Not Satisfied App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-NSAT-MOIST",
            "preferred_name": "Moisture Content",
            "description": "Moisture requirement.",
            "requirement_type": "MOISTURE",
            "property_definition_id": str(definition.id),
            "min_value": 0.0,
            "max_value": 5.0,
            "is_mandatory": True,
        },
        headers=ws["headers"],
    )

    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    data = eval_resp.json()
    assert data["assessment"]["overall_outcome"] == "NOT_SATISFIED"
    assert data["requirement_assessments"][0]["outcome"] == "NOT_SATISFIED"


def test_evaluate_evidence_missing(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """When no observation matches a requirement, the outcome is EVIDENCE_MISSING."""
    ws = material_workspace()
    _concept, profile = _make_concept_and_profile(
        db_session, ws["organisation_id"], concept_code="MAT-EMISS-01"
    )
    definition = property_definition_factory(
        property_code="PROP-DENS",
        preferred_name="Density",
        canonical_unit="g/cm3",
    )
    # No observation for this profile at all

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "EMISS-APP",
            "preferred_name": "Evidence Missing App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-EMISS-DENS",
            "preferred_name": "Density",
            "description": "Density requirement.",
            "requirement_type": "DENSITY",
            "property_definition_id": str(definition.id),
            "min_value": 1.0,
            "max_value": 3.0,
            "is_mandatory": True,
        },
        headers=ws["headers"],
    )

    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    data = eval_resp.json()
    assert data["assessment"]["overall_outcome"] == "EVIDENCE_MISSING"
    assert data["requirement_assessments"][0]["outcome"] == "EVIDENCE_MISSING"


def test_suitability_assessment_organisation_isolation(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """Organisation B cannot see Organisation A's suitability assessments."""
    ws_a = material_workspace(email="suit_iso_a@example.com")
    ws_b = material_workspace(email="suit_iso_b@example.com")

    _concept, profile = _make_concept_and_profile(
        db_session, ws_a["organisation_id"], concept_code="MAT-ISO-01"
    )
    definition = property_definition_factory(
        property_code="PROP-ISO", preferred_name="Prop"
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "ISO-APP",
            "preferred_name": "Isolated App",
            "scope": "ORGANISATION",
        },
        headers=ws_a["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-ISO",
            "preferred_name": "ISO Requirement",
            "requirement_type": "OTHER",
            "property_definition_id": str(definition.id),
            "is_mandatory": True,
        },
        headers=ws_a["headers"],
    )

    client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws_a["headers"],
    )

    # Org B cannot list Org A's assessments
    list_resp = client.get(
        "/api/v1/material-intelligence/suitability",
        headers=ws_b["headers"],
    )
    assert list_resp.status_code == 200
    assert list_resp.json() == []


def test_suitability_list_and_get(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """Assessments can be listed and retrieved by ID."""
    ws = material_workspace()
    _concept, profile = _make_concept_and_profile(
        db_session, ws["organisation_id"], concept_code="MAT-LIST-01"
    )
    definition = property_definition_factory(
        property_code="PROP-LIST", preferred_name="Prop"
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "LIST-APP",
            "preferred_name": "List App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-LIST",
            "preferred_name": "List Requirement",
            "requirement_type": "OTHER",
            "property_definition_id": str(definition.id),
            "is_mandatory": True,
        },
        headers=ws["headers"],
    )

    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    assessment_id = eval_resp.json()["assessment"]["id"]

    # Get by ID
    get_resp = client.get(
        f"/api/v1/material-intelligence/suitability/{assessment_id}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200, get_resp.text
    assert get_resp.json()["id"] == assessment_id

    # List assessments
    list_resp = client.get(
        "/api/v1/material-intelligence/suitability",
        headers=ws["headers"],
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1


def test_suitability_get_requirement_assessments(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """The per-requirement assessment endpoint returns requirement details."""
    ws = material_workspace()
    _concept, profile = _make_concept_and_profile(
        db_session, ws["organisation_id"], concept_code="MAT-REQASSESS-01"
    )
    definition = property_definition_factory(
        property_code="PROP-REQASSESS", preferred_name="Prop"
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "REQASSESS-APP",
            "preferred_name": "Req Assess App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-REQASSESS",
            "preferred_name": "Req Assess Requirement",
            "requirement_type": "CHEMICAL_COMPOSITION",
            "property_definition_id": str(definition.id),
            "is_mandatory": True,
        },
        headers=ws["headers"],
    )

    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    assessment_id = eval_resp.json()["assessment"]["id"]

    req_assess_resp = client.get(
        f"/api/v1/material-intelligence/suitability/{assessment_id}/requirements",
        headers=ws["headers"],
    )
    assert req_assess_resp.status_code == 200, req_assess_resp.text
    req_assessments = req_assess_resp.json()
    assert len(req_assessments) == 1
    assert req_assessments[0]["requirement_name"] == "Req Assess Requirement"
    assert req_assessments[0]["requirement_type"] == "CHEMICAL_COMPOSITION"


def test_update_suitability_status(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """A suitability assessment status can be updated."""
    ws = material_workspace()
    _concept, profile = _make_concept_and_profile(
        db_session, ws["organisation_id"], concept_code="MAT-STATUS-01"
    )
    definition = property_definition_factory(
        property_code="PROP-STATUS", preferred_name="Prop"
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "STATUS-APP",
            "preferred_name": "Status App",
            "scope": "ORGANISATION",
        },
        headers=ws["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-STATUS",
            "preferred_name": "Status Requirement",
            "requirement_type": "OTHER",
            "property_definition_id": str(definition.id),
            "is_mandatory": True,
        },
        headers=ws["headers"],
    )

    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    assessment_id = eval_resp.json()["assessment"]["id"]
    assert eval_resp.json()["assessment"]["assessment_status"] == "COMPLETED"

    # Update to REQUIRES_REVIEW
    patch_resp = client.patch(
        f"/api/v1/material-intelligence/suitability/{assessment_id}/status",
        json={"assessment_status": "REQUIRES_REVIEW"},
        headers=ws["headers"],
    )
    assert patch_resp.status_code == 200, patch_resp.text
    assert patch_resp.json()["assessment_status"] == "REQUIRES_REVIEW"


def test_suitability_cross_org_access_rejected(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    property_definition_factory: Callable[..., Any],
) -> None:
    """Cross-organisation access to suitability assessments is rejected."""
    ws_a = material_workspace(email="cross_suit_a@example.com")
    ws_b = material_workspace(email="cross_suit_b@example.com")

    _concept, profile = _make_concept_and_profile(
        db_session, ws_a["organisation_id"], concept_code="MAT-CROSS-01"
    )
    definition = property_definition_factory(
        property_code="PROP-CROSS", preferred_name="Prop"
    )

    app_resp = client.post(
        "/api/v1/material-intelligence/applications",
        json={
            "application_code": "CROSS-APP",
            "preferred_name": "Cross App",
            "scope": "ORGANISATION",
        },
        headers=ws_a["headers"],
    )
    app_id = app_resp.json()["id"]

    client.post(
        f"/api/v1/material-intelligence/applications/{app_id}/requirements",
        json={
            "requirement_code": "REQ-CROSS",
            "preferred_name": "Cross Requirement",
            "requirement_type": "OTHER",
            "property_definition_id": str(definition.id),
            "is_mandatory": True,
        },
        headers=ws_a["headers"],
    )

    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": app_id,
        },
        headers=ws_a["headers"],
    )
    assert eval_resp.status_code == 201, eval_resp.text
    assessment_id = eval_resp.json()["assessment"]["id"]

    # Org B cannot get Org A's assessment
    get_resp = client.get(
        f"/api/v1/material-intelligence/suitability/{assessment_id}",
        headers=ws_b["headers"],
    )
    assert get_resp.status_code in (403, 404), get_resp.text
