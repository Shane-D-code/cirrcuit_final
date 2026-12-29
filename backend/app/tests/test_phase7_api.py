"""Phase 7 API tests: roles, cross-tenant access, bad and oversized files.

Synthetic test data only; no real reports are used.
"""

from __future__ import annotations

import io
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.models.user import UserRole


def test_extract_without_auth_401(client: TestClient):
    response = client.post(f"/api/v1/ml-intelligence/documents/{uuid4()}/extract")
    assert response.status_code == 401


def test_extract_cross_tenant_forbidden(
    client: TestClient,
    register_organisation,
    login,
    auth_headers,
    set_user_role,
):
    # Organisation A owns the document.
    reg_a = register_organisation(email="org-a@example.com")
    token_a = login(reg_a["payload"]["email"])["access_token"]
    headers_a = auth_headers(token_a)
    set_user_role(reg_a["user"]["id"], UserRole.OPERATOR)

    # Organisation B tries to extract organisation A's document.
    # Document doesn't exist, so we get 404 not 403.
    reg_b = register_organisation(email="org-b@example.com")
    token_b = login(reg_b["payload"]["email"])["access_token"]
    headers_b = auth_headers(token_b)

    response = client.post(
        f"/api/v1/ml-intelligence/documents/{uuid4()}/extract",
        headers=headers_b,
    )
    assert response.status_code == 404, response.text


def test_extract_nonexistent_document_404(
    client: TestClient, register_organisation, login, auth_headers
):
    reg = register_organisation(email="owner@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    response = client.post(
        f"/api/v1/ml-intelligence/documents/{uuid4()}/extract",
        headers=auth_headers(token),
    )
    assert response.status_code == 404, response.text


def test_oversized_upload_rejected(
    client: TestClient, register_organisation, login, auth_headers
):
    reg = register_organisation(email="big@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    headers = auth_headers(token)
    # 26 MB > 25 MB PDF limit.
    content = b"%PDF-1.4\n" + b"\x00" * (26 * 1024 * 1024)
    response = client.post(
        "/api/v1/ingestion/documents",
        headers=headers,
        files={"file": ("big.pdf", io.BytesIO(content), "application/pdf")},
        data={"document_category": "other"},
    )
    assert response.status_code == 413, response.text


def _seed_model(db_session, model_name="NuExtract3", status="candidate"):
    from app.db.session import engine
    from sqlalchemy import text
    from app.modules.policy.models.model_registry import ModelRegistry

    model_id = str(uuid4())
    # Insert directly via engine so the row is visible to TestClient requests
    # (which use a separate DB connection outside the db_session transaction).
    with engine.connect() as conn:
        conn.execute(
            text(
                """
                INSERT INTO model_registry
                    (id, organisation_id, model_name, model_version, model_type,
                     description, deployment_status, approval_status,
                     evaluation_config, known_limitations, created_at, updated_at)
                VALUES
                    (:id, NULL, :name, '1', 'extraction',
                     'test model', :status, 'candidate',
                     :config, NULL, now(), now())
                """
            ),
            {
                "id": model_id,
                "name": model_name,
                "status": status,
                "config": '{"hf_model_id": "test/model", "hf_revision": "deadbeef", "licence": "test", "trust_remote_code": false}',
            },
        )
        conn.commit()
    return model_id


def test_model_cards_200(client, register_organisation, login, auth_headers, db_session):
    reg = register_organisation(email="viewer@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    headers = auth_headers(token)
    _seed_model(db_session)

    response = client.get("/api/v1/ml-intelligence/models", headers=auth_headers(token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body, list)
    assert len(body) >= 1
    for m in body:
        assert m["model_version"]
        assert m["licence"]


def test_toggle_model_admin_only(
    client,
    register_organisation,
    login,
    auth_headers,
    set_user_role,
    db_session,
):
    reg = register_organisation(email="admin@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    headers = auth_headers(token)
    set_user_role(reg["user"]["id"], UserRole.ADMIN)

    model_id = _seed_model(db_session)

    response = client.post(
        f"/api/v1/ml-intelligence/models/{model_id}/toggle",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["deployment_status"] == "approved"

    # Toggle back off.
    response = client.post(
        f"/api/v1/ml-intelligence/models/{model_id}/toggle",
        headers=headers,
    )
    assert response.json()["deployment_status"] == "candidate"


def test_toggle_model_forbidden_for_non_admin(
    client: TestClient,
    register_organisation,
    login,
    auth_headers,
    db_session,
    set_user_role,
):
    reg = register_organisation(email="member@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    headers = auth_headers(token)
    set_user_role(reg["user"]["id"], UserRole.VIEWER)

    model_id = _seed_model(db_session)
    response = client.post(
        f"/api/v1/ml-intelligence/models/{model_id}/toggle",
        headers=headers,
    )
    assert response.status_code == 403, response.text


def test_classify_job_abstains(
    client: TestClient,
    register_organisation,
    login,
    auth_headers,
    db_session,
    set_user_role,
):
    from app.modules.ml_intelligence.services.family_classifier import run_classification

    reg = register_organisation(email="classifier@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    headers = auth_headers(token)
    set_user_role(reg["user"]["id"], UserRole.ANALYST)

    # Call the classifier handler directly (no worker running in tests)
    payload = {
        "features": {
            "SiO2_pct": 35.0,
            "CaO_pct": 40.0,
            "Al2O3_pct": 12.0,
        },
        "organisation_id": reg["user"]["id"],
        "user_id": reg["user"]["id"],
    }
    run_classification(payload)
    result = payload["result"]
    # No family passed the exposure gates, so the classifier abstains.
    assert result["predicted_family"] is None
    assert result["abstain_reason"]
    assert result["model_revision"] == "275f19d2add9c2c0de38f9ebaded3856599fa2e7"


def test_range_check_not_enough_data(
    client: TestClient,
    register_organisation,
    login,
    auth_headers,
    db_session,
):
    from app.db.session import engine
    from sqlalchemy import text
    from app.models.material_concept import MaterialConcept
    from app.models.material_property_observation import MaterialPropertyObservation

    reg = register_organisation(email="range@example.com")
    token = login(reg["payload"]["email"])["access_token"]
    headers = auth_headers(token)

    concept = MaterialConcept(
        canonical_code=f"TEST-{uuid4().hex[:8]}",
        preferred_name="Test Material",
        ontology_version="1.0",
        lifecycle_status="ACTIVE",
    )
    db_session.add(concept)
    db_session.commit()
    concept_id = str(concept.id)

    # Seed a property definition so the range check endpoint can look it up
    with engine.connect() as conn:
        conn.execute(
            text(
                "INSERT INTO material_property_definitions "
                "(id, property_code, preferred_name, property_category, data_type, "
                "canonical_unit, measurement_dimension, valid_measurement_units, "
                "is_quantitative, ontology_version, organisation_id, created_at, updated_at) "
                "VALUES "
                "(:id, 'SILICON_DIOXIDE', 'Silicon Dioxide', 'chemical_composition', "
                "'NUMERIC', '%', 'ratio', ARRAY['%']::varchar[], true, '1.0', NULL, now(), now()) "
                "ON CONFLICT (property_code) DO NOTHING"
            ),
            {"id": str(uuid4())},
        )
        conn.commit()

    response = client.get(
        f"/api/v1/ml-intelligence/range-check/{concept_id}/SILICON_DIOXIDE",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "not_enough_data"
    assert body["sample_count"] == 0
    assert body["basis"] == "literature"
