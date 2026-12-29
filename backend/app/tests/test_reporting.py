"""Tests for Phase 6: assessment reporting.

Covers report generation from real suitability assessments, PDF download,
report history, organisation isolation and reproducibility inputs.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.industrial_application import (
    ApplicationRequirement,
    IndustrialApplication,
)
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.property_definition import PropertyDefinition


def _make_profile_and_concept(
    db_session: Session,
    organisation_id: str | UUID,
) -> tuple[MaterialConcept, MaterialProfile]:
    org_id = UUID(str(organisation_id))
    concept = MaterialConcept(
        canonical_code=f"MAT-RPT-{uuid4_hex()}",
        preferred_name="Report Test Material",
        material_type="waste",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.flush()
    profile = MaterialProfile(
        material_concept_id=concept.id,
        profile_type="BATCH",
        profile_name="Batch 2024-01",
        organisation_id=org_id,
        profile_status="ACTIVE",
    )
    db_session.add(profile)
    db_session.flush()
    return concept, profile


def _make_property_def(db_session: Session, org_id: UUID) -> PropertyDefinition:
    definition = PropertyDefinition(
        property_code=f"PROP-RPT-{uuid4_hex()}",
        preferred_name="Silicon Dioxide",
        property_category="chemical_composition",
        data_type="NUMERIC",
        canonical_unit="percentage",
        measurement_dimension="ratio",
        ontology_version="1.0",
        organisation_id=org_id,
    )
    db_session.add(definition)
    db_session.flush()
    return definition


def _make_observation(
    db_session: Session,
    profile: MaterialProfile,
    concept: MaterialConcept,
    property_def: PropertyDefinition,
) -> MaterialPropertyObservation:
    obs = MaterialPropertyObservation(
        material_profile_id=profile.id,
        material_concept_id=concept.id,
        property_definition_id=property_def.id,
        property_name="Silicon Dioxide",
        canonical_property="Silicon Dioxide",
        raw_value="60.0",
        numeric_value=60.0,
        canonical_unit="percentage",
        normalised_value=60.0,
        observation_status="VERIFIED",
        confidence_score=0.95,
        observed_at=datetime.now(UTC),
        organisation_id=profile.organisation_id,
    )
    db_session.add(obs)
    db_session.flush()
    return obs


def _make_application_and_requirement(
    db_session: Session,
    organisation_id: str | UUID,
    property_def: PropertyDefinition,
) -> tuple[IndustrialApplication, ApplicationRequirement]:
    org_id = UUID(str(organisation_id))
    app = IndustrialApplication(
        application_code=f"APP-RPT-{uuid4_hex()}",
        preferred_name="Cement manufacture",
        industrial_sector="Construction",
        scope="ORGANISATION",
        organisation_id=org_id,
        ontology_version="1.0",
        is_active=True,
    )
    db_session.add(app)
    db_session.flush()
    req = ApplicationRequirement(
        application_id=app.id,
        requirement_code="REQ-SiO2",
        preferred_name="Silicon dioxide content",
        requirement_type="CHEMICAL_COMPOSITION",
        property_definition_id=property_def.id,
        min_value=50.0,
        max_value=70.0,
        required_unit="percentage",
        is_mandatory=True,
        test_method="XRF",
        measurement_basis="dry",
    )
    db_session.add(req)
    db_session.flush()
    return app, req


def uuid4_hex() -> str:
    import uuid

    return uuid.uuid4().hex[:8]


def _auth_headers(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    *,
    email: str,
) -> dict[str, str]:
    org_resp = register_organisation(email=email, organisation_name="Report Org")
    user = org_resp["user"]
    login_resp = login(user["email"])
    token = login_resp["access_token"]
    return {"Authorization": f"Bearer {token}"}, user


def test_generate_list_get_download_report(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    headers = ws["headers"]
    org_id = ws["organisation_id"]

    concept, profile = _make_profile_and_concept(db_session, org_id)
    property_def = _make_property_def(db_session, UUID(org_id))
    _make_observation(db_session, profile, concept, property_def)
    app, _req = _make_application_and_requirement(db_session, org_id, property_def)
    db_session.commit()

    # Run suitability assessment via the API.
    eval_resp = client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={
            "material_profile_id": str(profile.id),
            "application_id": str(app.id),
        },
        headers=headers,
    )
    assert eval_resp.status_code == 201, eval_resp.text
    eval_resp.json()["assessment"]

    # Generate the report.
    gen_resp = client.post(
        "/api/v1/reports",
        json={
            "material_profile_id": str(profile.id),
            "application_id": str(app.id),
            "title": "Cement suitability report",
        },
        headers=headers,
    )
    assert gen_resp.status_code == 201, gen_resp.text
    report = gen_resp.json()
    assert report["title"] == "Cement suitability report"
    assert report["status"] == "GENERATED"
    assert report["storage_key"] is not None
    assert report["sha256_checksum"] is not None
    assert report["input_snapshot"] is not None
    assert report["material_profile_id"] == str(profile.id)
    assert report["application_id"] == str(app.id)

    report_id = report["id"]

    # List reports.
    list_resp = client.get("/api/v1/reports", headers=headers)
    assert list_resp.status_code == 200, list_resp.text
    data = list_resp.json()
    assert data["total"] >= 1
    assert any(r["id"] == report_id for r in data["items"])

    # Get report.
    get_resp = client.get(f"/api/v1/reports/{report_id}", headers=headers)
    assert get_resp.status_code == 200, get_resp.text
    assert get_resp.json()["id"] == report_id

    # Download PDF.
    down_resp = client.get(f"/api/v1/reports/{report_id}/download", headers=headers)
    assert down_resp.status_code == 200, down_resp.text
    assert down_resp.headers["content-type"] == "application/pdf"
    body = down_resp.content
    assert body.startswith(b"%PDF")
    assert len(body) > 1000


def test_report_input_snapshot_is_reproducible(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    headers = ws["headers"]
    org_id = ws["organisation_id"]

    concept, profile = _make_profile_and_concept(db_session, org_id)
    property_def = _make_property_def(db_session, UUID(org_id))
    _make_observation(db_session, profile, concept, property_def)
    app, _req = _make_application_and_requirement(db_session, org_id, property_def)
    db_session.commit()

    client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={"material_profile_id": str(profile.id), "application_id": str(app.id)},
        headers=headers,
    )

    gen = client.post(
        "/api/v1/reports",
        json={
            "material_profile_id": str(profile.id),
            "application_id": str(app.id),
        },
        headers=headers,
    )
    assert gen.status_code == 201, gen.text
    snapshot = gen.json()["input_snapshot"]
    assert snapshot["material_profile"]["profile_name"] == profile.profile_name
    assert snapshot["application"]["application_code"] == app.application_code
    assert snapshot["assessment"]["overall_outcome"] is not None
    assert len(snapshot["requirements"]) >= 1
    # Every requirement carries its outcome and evidence reference.
    for r in snapshot["requirements"]:
        assert "outcome" in r
        assert "standard_detail" in r


def test_cross_tenant_report_isolation(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
) -> None:
    ws_a = material_workspace()
    headers_a = ws_a["headers"]
    org_a_id = ws_a["organisation_id"]

    concept, profile = _make_profile_and_concept(db_session, org_a_id)
    property_def = _make_property_def(db_session, UUID(org_a_id))
    _make_observation(db_session, profile, concept, property_def)
    app, _req = _make_application_and_requirement(db_session, org_a_id, property_def)
    db_session.commit()

    client.post(
        "/api/v1/material-intelligence/suitability/evaluate",
        json={"material_profile_id": str(profile.id), "application_id": str(app.id)},
        headers=headers_a,
    )
    gen = client.post(
        "/api/v1/reports",
        json={
            "material_profile_id": str(profile.id),
            "application_id": str(app.id),
        },
        headers=headers_a,
    )
    assert gen.status_code == 201, gen.text
    report_id = gen.json()["id"]

    # Org B registers and logs in.
    org_b = register_organisation(email="orgb-rpt@example.com")
    headers_b = {
        "Authorization": f"Bearer {login(org_b['user']['email'])['access_token']}"
    }

    # Org B cannot read Org A's report.
    get_resp = client.get(f"/api/v1/reports/{report_id}", headers=headers_b)
    assert get_resp.status_code == 404, get_resp.text

    # Org B cannot download Org A's report.
    down_resp = client.get(f"/api/v1/reports/{report_id}/download", headers=headers_b)
    assert down_resp.status_code == 404, down_resp.text

    # Org B's own report list is empty.
    list_resp = client.get("/api/v1/reports", headers=headers_b)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 0


def test_report_not_found(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    headers = ws["headers"]
    import uuid

    resp = client.get(f"/api/v1/reports/{uuid.uuid4()}", headers=headers)
    assert resp.status_code == 404, resp.text


def test_report_requires_assessment(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    headers = ws["headers"]
    org_id = ws["organisation_id"]

    _concept, profile = _make_profile_and_concept(db_session, org_id)
    property_def = _make_property_def(db_session, UUID(org_id))
    app, _req = _make_application_and_requirement(db_session, org_id, property_def)
    db_session.commit()
    # No suitability assessment run.

    resp = client.post(
        "/api/v1/reports",
        json={
            "material_profile_id": str(profile.id),
            "application_id": str(app.id),
        },
        headers=headers,
    )
    assert resp.status_code == 404, resp.text


def test_unauthenticated_reports_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/reports", json={"material_profile_id": "x", "application_id": "y"}
    )
    assert resp.status_code == 401, resp.text
    resp = client.get("/api/v1/reports")
    assert resp.status_code == 401, resp.text
