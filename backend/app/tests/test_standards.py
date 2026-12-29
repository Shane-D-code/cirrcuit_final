"""Tests for the standards intelligence module.

Covers standards, editions and clauses: CRUD, organisation scoping, governance
state transitions, role-based access, verification status, and cross-tenant
isolation.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _standard_payload(sequence: int) -> dict:
    return {
        "standard_id": f"TEST-STD-{sequence}",
        "title": f"Test Standard {sequence}",
        "publisher": "Test Publisher",
        "jurisdiction": "GB",
        "industry": "Construction",
        "material_category": "Aggregates",
        "application_category": "Concrete",
        "source_reference": "https://example.org/std",
        "verification_status": "unverified",
        "status": "DRAFT",
        "is_global_reference": True,
    }


def test_create_and_list_standards(
    client: TestClient,
    material_workspace,
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    response = client.post(
        "/api/v1/standards", json=_standard_payload(1), headers=headers
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["standard_id"] == "TEST-STD-1"
    assert data["title"] == "Test Standard 1"
    assert data["status"] == "DRAFT"
    assert data["verification_status"] == "unverified"
    assert data["is_global_reference"] is True

    # List: global standards visible to the organisation.
    response = client.get("/api/v1/standards", headers=headers)
    assert response.status_code == 200, response.text
    standards = response.json()
    assert any(s["standard_id"] == "TEST-STD-1" for s in standards)

    filtered = client.get(
        "/api/v1/standards",
        params={"verification_status": "unverified", "limit": 5},
        headers=headers,
    )
    assert filtered.status_code == 200, filtered.text
    assert any(s["standard_id"] == "TEST-STD-1" for s in filtered.json())


def test_duplicate_standard_id_rejected(
    client: TestClient,
    material_workspace,
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    client.post("/api/v1/standards", json=_standard_payload(2), headers=headers)
    response = client.post(
        "/api/v1/standards", json=_standard_payload(2), headers=headers
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "standard_exists"


def test_get_standard_and_update(
    client: TestClient,
    material_workspace,
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    create = client.post(
        "/api/v1/standards", json=_standard_payload(3), headers=headers
    )
    standard_id = create.json()["id"]

    response = client.get(f"/api/v1/standards/{standard_id}", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["title"] == "Test Standard 3"

    response = client.patch(
        f"/api/v1/standards/{standard_id}",
        json={"title": "Updated Test Standard 3", "verification_status": "verified"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["title"] == "Updated Test Standard 3"
    assert response.json()["verification_status"] == "verified"


def test_create_standard_rejects_viewer(
    client: TestClient,
    material_workspace,
    set_user_role,
) -> None:
    from app.models.user import UserRole

    workspace = material_workspace(role=UserRole.VIEWER)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.VIEWER)

    response = client.post(
        "/api/v1/standards", json=_standard_payload(4), headers=headers
    )
    assert response.status_code == 403, response.text


def test_cross_tenant_standard_not_visible(
    client: TestClient,
    material_workspace,
    register_organisation,
    login,
) -> None:
    # Org A creates an organisation-scoped standard (not global).
    workspace_a = material_workspace(role=None)
    headers_a = workspace_a["headers"]
    payload = _standard_payload(5)
    payload["is_global_reference"] = False
    create = client.post("/api/v1/standards", json=payload, headers=headers_a)
    assert create.status_code == 201, create.text
    standard_id = create.json()["id"]

    # Org B registers and logs in.
    org_b = register_organisation(email="orgb@example.com")
    login(org_b["user"]["email"])
    token_b = client.post(
        "/api/v1/auth/login",
        json={"email": org_b["user"]["email"], "password": "CircuitTest!2026"},
    ).json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Org B cannot read Org A's organisation-scoped standard.
    response = client.get(f"/api/v1/standards/{standard_id}", headers=headers_b)
    assert response.status_code == 404, response.text

    # Org B cannot update it.
    response = client.patch(
        f"/api/v1/standards/{standard_id}",
        json={"title": "Tampered"},
        headers=headers_b,
    )
    assert response.status_code == 404, response.text


def test_global_standard_readable_by_all_organisations(
    client: TestClient,
    material_workspace,
    register_organisation,
    login,
) -> None:
    # Org A creates a global standard.
    workspace_a = material_workspace(role=None)
    headers_a = workspace_a["headers"]
    create = client.post(
        "/api/v1/standards", json=_standard_payload(5), headers=headers_a
    )
    assert create.status_code == 201, create.text
    standard_id = create.json()["id"]

    # Org B registers and logs in.
    org_b = register_organisation(email="orgb@example.com")
    login(org_b["user"]["email"])
    token_b = client.post(
        "/api/v1/auth/login",
        json={"email": org_b["user"]["email"], "password": "CircuitTest!2026"},
    ).json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Org B can read the global standard (organisation_id NULL = global).
    response = client.get(f"/api/v1/standards/{standard_id}", headers=headers_b)
    assert response.status_code == 200, response.text
    assert response.json()["standard_id"] == "TEST-STD-5"


def test_create_edition_and_clause(
    client: TestClient,
    material_workspace,
    property_definition_factory,
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    definition = property_definition_factory()

    create = client.post(
        "/api/v1/standards", json=_standard_payload(6), headers=headers
    )
    standard_id = create.json()["id"]

    edition_payload = {
        "edition": "2021",
        "publication_date": "2021-01-01",
        "effective_date": "2021-06-01",
        "status": "DRAFT",
        "source_reference": "https://example.org/std/2021",
    }
    response = client.post(
        f"/api/v1/standards/{standard_id}/editions",
        json=edition_payload,
        headers=headers,
    )
    assert response.status_code == 201, response.text
    edition = response.json()
    edition_id = edition["id"]
    assert edition["edition"] == "2021"

    clause_payload = {
        "clause_number": "5.2",
        "subclause_number": "5.2.1",
        "clause_title": "Chemical composition requirements",
        "requirement_id": "REQ-5.2.1",
        "requirement_description": "Silicon dioxide content limits.",
        "applicable_material": "Fly ash",
        "applicable_application": "Cement",
        "required_property_id": str(definition.id),
        "unit": "%",
        "min_value": 0.0,
        "max_value": 15.0,
        "test_method": "ASTM C311",
        "test_conditions": "Dry basis",
        "applicability": "Mandatory",
        "source_reference": "https://example.org/std/2021#5.2.1",
        "verification_status": "unverified",
    }
    response = client.post(
        f"/api/v1/standards/{standard_id}/editions/{edition_id}/clauses",
        json=clause_payload,
        headers=headers,
    )
    assert response.status_code == 201, response.text
    clause = response.json()
    assert clause["clause_number"] == "5.2"
    assert clause["min_value"] == 0.0
    assert clause["max_value"] == 15.0

    # List clauses.
    response = client.get(
        f"/api/v1/standards/{standard_id}/editions/{edition_id}/clauses",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    clauses = response.json()
    assert len(clauses) == 1
    assert clauses[0]["id"] == clause["id"]

    # List editions.
    response = client.get(f"/api/v1/standards/{standard_id}/editions", headers=headers)
    assert response.status_code == 200, response.text
    editions = response.json()
    assert len(editions) == 1


def test_governance_review_transition(
    client: TestClient,
    material_workspace,
    set_user_role,
) -> None:
    from app.models.user import UserRole

    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    create = client.post(
        "/api/v1/standards", json=_standard_payload(7), headers=headers
    )
    standard_id = create.json()["id"]

    # DRAFT -> UNDER_REVIEW by reviewer (ADMIN).
    set_user_role(workspace["user_id"], UserRole.ADMIN)
    response = client.post(
        f"/api/v1/standards/{standard_id}/review",
        json={"status": "UNDER_REVIEW", "review_notes": "Under review"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "UNDER_REVIEW"

    # UNDER_REVIEW -> VERIFIED -> PUBLISHED (governance is sequential).
    response = client.post(
        f"/api/v1/standards/{standard_id}/review",
        json={"status": "VERIFIED", "review_notes": "Verified"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "VERIFIED"

    response = client.post(
        f"/api/v1/standards/{standard_id}/review",
        json={"status": "PUBLISHED", "review_notes": "Published"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "PUBLISHED"

    # Non-reviewer cannot review.
    set_user_role(workspace["user_id"], UserRole.VIEWER)
    response = client.post(
        f"/api/v1/standards/{standard_id}/review",
        json={"status": "DRAFT", "review_notes": "Back"},
        headers=headers,
    )
    assert response.status_code == 403, response.text


def test_invalid_transition_rejected(
    client: TestClient,
    material_workspace,
    set_user_role,
) -> None:
    from app.models.user import UserRole

    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ADMIN)

    create = client.post(
        "/api/v1/standards", json=_standard_payload(8), headers=headers
    )
    standard_id = create.json()["id"]

    # Invalid direct transition DRAFT -> PUBLISHED (must go via UNDER_REVIEW,
    # VERIFIED).
    response = client.post(
        f"/api/v1/standards/{standard_id}/review",
        json={"status": "PUBLISHED"},
        headers=headers,
    )
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "invalid_transition"


def test_reference_metadata_endpoints(
    client: TestClient,
    material_workspace,
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    response = client.get(
        "/api/v1/standards/reference/governance-states", headers=headers
    )
    assert response.status_code == 200, response.text
    states = response.json()
    assert "DRAFT" in states
    assert "PUBLISHED" in states
    assert "WITHDRAWN" in states

    response = client.get(
        "/api/v1/standards/reference/verification-statuses", headers=headers
    )
    assert response.status_code == 200, response.text
    statuses = response.json()
    assert "unverified" in statuses
    assert "verified" in statuses


def test_unauthenticated_requests_rejected(
    client: TestClient,
) -> None:
    response = client.post("/api/v1/standards", json=_standard_payload(9))
    assert response.status_code == 401, response.text

    response = client.get("/api/v1/standards")
    assert response.status_code == 401, response.text
