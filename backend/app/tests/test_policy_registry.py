"""Tests for the Policy Intelligence source registry (Milestone 8A).

Covers regulatory authorities, sources, policy documents, versions,
amendments, clause candidates, extraction candidates and the human review
workspace: CRUD, permissions, versioning, review lifecycle, cross-tenant
isolation and audit.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _authority_payload(sequence: int) -> dict:
    return {
        "name": f"Test Authority {sequence}",
        "jurisdiction": "IN",
        "authority_type": "central",
        "source_tier": "statutory",
        "verification_status": "unverified",
    }


def _source_payload(sequence: int) -> dict:
    return {
        "name": f"Test Source {sequence}",
        "url": f"https://example.gov.in/source{sequence}",
        "access_terms": "Open government data licence",
        "reliability_score": 0.9,
    }


def _document_payload(sequence: int) -> dict:
    return {
        "document_id": f"MOEFCC/FA/{2020 + sequence}",
        "title": f"Test Policy Document {sequence}",
        "document_type": "GAZETTE_NOTIFICATION",
        "jurisdiction": "IN",
        "publication_date": "2024-01-15",
        "effective_date": "2024-04-01",
        "source_url": f"https://egazette.gov.in/doc{sequence}",
        "verification_status": "unverified",
        "review_status": "pending",
    }


def _extraction_payload() -> dict:
    return {
        "extractor_version": "policy-extractor-0.1.0",
        "extraction_version": "1.0",
        "candidate_data": {
            "clauses": [
                {
                    "clause_reference": "4(1)",
                    "clause_type": "OBLIGATION",
                    "clause_text": "Every producer shall store ash safely.",
                }
            ]
        },
        "confidence_score": 0.85,
        "provenance": {"stage": "semantic_extraction", "page": 3},
    }


# ---------------------------------------------------------------------------
# Authorities
# ---------------------------------------------------------------------------


def test_create_and_list_authorities(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    response = client.post(
        "/api/v1/policy/authorities", json=_authority_payload(1), headers=headers
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == "Test Authority 1"
    assert data["jurisdiction"] == "IN"
    assert data["verification_status"] == "unverified"
    assert data["is_global_reference"] is False

    response = client.get("/api/v1/policy/authorities", headers=headers)
    assert response.status_code == 200, response.text
    authorities = response.json()
    assert any(a["name"] == "Test Authority 1" for a in authorities)


def test_create_authority_rejects_viewer(
    client: TestClient, material_workspace, set_user_role
) -> None:
    from app.models.user import UserRole

    workspace = material_workspace(role=None)
    set_user_role(workspace["user_id"], UserRole.VIEWER)
    headers = workspace["headers"]

    response = client.post(
        "/api/v1/policy/authorities", json=_authority_payload(2), headers=headers
    )
    assert response.status_code == 403, response.text


def test_get_and_update_authority(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    create = client.post(
        "/api/v1/policy/authorities", json=_authority_payload(3), headers=headers
    )
    authority_id = create.json()["id"]

    response = client.get(f"/api/v1/policy/authorities/{authority_id}", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["name"] == "Test Authority 3"

    response = client.patch(
        f"/api/v1/policy/authorities/{authority_id}",
        json={"verification_status": "verified"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["verification_status"] == "verified"


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------


def test_create_and_list_sources(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    auth = client.post(
        "/api/v1/policy/authorities", json=_authority_payload(4), headers=headers
    )
    authority_id = auth.json()["id"]

    response = client.post(
        "/api/v1/policy/sources",
        json={**_source_payload(1), "authority_id": authority_id},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == "Test Source 1"
    assert data["authority_id"] == authority_id

    response = client.get(
        f"/api/v1/policy/sources?authority_id={authority_id}", headers=headers
    )
    assert response.status_code == 200, response.text
    sources = response.json()
    assert any(s["name"] == "Test Source 1" for s in sources)


def test_source_requires_visible_authority(
    client: TestClient, material_workspace
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    # Use a made-up authority id the organisation has not registered.
    response = client.post(
        "/api/v1/policy/sources",
        json={
            **_source_payload(2),
            "authority_id": "00000000-0000-0000-0000-000000000000",
        },
        headers=headers,
    )
    assert response.status_code == 404, response.text


# ---------------------------------------------------------------------------
# Policy documents
# ---------------------------------------------------------------------------


def test_create_and_list_documents(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    response = client.post(
        "/api/v1/policy/documents", json=_document_payload(1), headers=headers
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["document_id"] == "MOEFCC/FA/2021"
    assert data["review_status"] == "pending"
    assert data["verification_status"] == "unverified"

    response = client.get("/api/v1/policy/documents", headers=headers)
    assert response.status_code == 200, response.text
    documents = response.json()
    assert any(d["document_id"] == "MOEFCC/FA/2021" for d in documents)


def test_duplicate_document_id_rejected(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    client.post("/api/v1/policy/documents", json=_document_payload(2), headers=headers)
    response = client.post(
        "/api/v1/policy/documents", json=_document_payload(2), headers=headers
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "duplicate_document"


def test_document_versioning(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    create = client.post(
        "/api/v1/policy/documents", json=_document_payload(3), headers=headers
    )
    document_id = create.json()["id"]

    response = client.post(
        f"/api/v1/policy/documents/{document_id}/versions",
        json={
            "snapshot_data": {"title": "v1 title"},
            "version_number": 1,
            "change_summary": "Initial publication",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    version = response.json()
    assert version["version_number"] == 1
    assert version["document_id"] == document_id


def test_link_amendment(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    parent = client.post(
        "/api/v1/policy/documents", json=_document_payload(4), headers=headers
    ).json()
    child = client.post(
        "/api/v1/policy/documents", json=_document_payload(5), headers=headers
    ).json()

    response = client.post(
        f"/api/v1/policy/documents/{parent['id']}/amendments",
        json={
            "amended_document_id": child["id"],
            "amendment_type": "AMENDMENT",
            "changed_clauses_summary": "Updated threshold values.",
            "legal_significance": "Changes the effective obligation.",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["amendment_type"] == "AMENDMENT"


def test_link_amendment_rejects_viewer(client: TestClient, material_workspace) -> None:
    from app.models.user import UserRole

    # Viewer in their own organisation attempts a reviewer-only action.
    workspace = material_workspace(role=UserRole.VIEWER)
    headers = workspace["headers"]

    response = client.post(
        "/api/v1/policy/documents/00000000-0000-0000-0000-000000000001/amendments",
        json={
            "amended_document_id": "00000000-0000-0000-0000-000000000002",
            "amendment_type": "AMENDMENT",
        },
        headers=headers,
    )
    assert response.status_code == 403, response.text


# ---------------------------------------------------------------------------
# Extractions and review
# ---------------------------------------------------------------------------


def test_create_extraction_pending_review(
    client: TestClient, material_workspace
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    doc = client.post(
        "/api/v1/policy/documents", json=_document_payload(8), headers=headers
    ).json()

    response = client.post(
        "/api/v1/policy/extractions",
        json={**_extraction_payload(), "document_id": doc["id"]},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["review_status"] == "pending"
    assert data["confidence_score"] == 0.85
    assert data["provenance"]["page"] == 3


def test_list_pending_review(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    doc = client.post(
        "/api/v1/policy/documents", json=_document_payload(9), headers=headers
    ).json()
    client.post(
        "/api/v1/policy/extractions",
        json={**_extraction_payload(), "document_id": doc["id"]},
        headers=headers,
    )

    response = client.get("/api/v1/policy/extractions/pending-review", headers=headers)
    assert response.status_code == 200, response.text
    assert len(response.json()) >= 1


def test_review_extraction_approve(client: TestClient, material_workspace) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    doc = client.post(
        "/api/v1/policy/documents", json=_document_payload(10), headers=headers
    ).json()
    extraction = client.post(
        "/api/v1/policy/extractions",
        json={**_extraction_payload(), "document_id": doc["id"]},
        headers=headers,
    ).json()
    extraction_id = extraction["id"]

    response = client.post(
        f"/api/v1/policy/extractions/{extraction_id}/review",
        json={
            "decision": "approved",
            "decision_reason": "Verified against gazette text.",
            "corrected_data": {
                "clauses": [
                    {
                        "clause_reference": "4(1)",
                        "clause_type": "OBLIGATION",
                        "clause_text": "Every producer shall store ash safely.",
                    }
                ]
            },
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["review_status"] == "approved"
    assert data["correction_reason"] == "Verified against gazette text."


def test_review_extraction_rejects_viewer(
    client: TestClient, material_workspace
) -> None:
    from app.models.user import UserRole

    # Viewer in their own organisation attempts a reviewer-only action.
    workspace = material_workspace(role=UserRole.VIEWER)
    headers = workspace["headers"]

    response = client.post(
        "/api/v1/policy/extractions/00000000-0000-0000-0000-000000000003/review",
        json={"decision": "approved"},
        headers=headers,
    )
    assert response.status_code == 403, response.text


def test_review_already_reviewed_extraction_rejected(
    client: TestClient, material_workspace
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    doc = client.post(
        "/api/v1/policy/documents", json=_document_payload(12), headers=headers
    ).json()
    extraction = client.post(
        "/api/v1/policy/extractions",
        json={**_extraction_payload(), "document_id": doc["id"]},
        headers=headers,
    ).json()

    # First review.
    client.post(
        f"/api/v1/policy/extractions/{extraction['id']}/review",
        json={"decision": "approved"},
        headers=headers,
    )
    # Second review should conflict.
    response = client.post(
        f"/api/v1/policy/extractions/{extraction['id']}/review",
        json={"decision": "rejected"},
        headers=headers,
    )
    assert response.status_code == 409, response.text


# ---------------------------------------------------------------------------
# Cross-tenant isolation
# ---------------------------------------------------------------------------


def test_cross_tenant_document_isolation(
    client: TestClient, register_organisation, login, auth_headers
) -> None:
    # Organisation A registers a document.
    org_a = register_organisation(email="polya@example.com", organisation_name="Org A")
    token_a = login(org_a["payload"]["email"])["access_token"]
    headers_a = auth_headers(token_a)

    doc = client.post(
        "/api/v1/policy/documents",
        json=_document_payload(13),
        headers=headers_a,
    ).json()

    # Organisation B cannot see it.
    org_b = register_organisation(email="polyb@example.com", organisation_name="Org B")
    token_b = login(org_b["payload"]["email"])["access_token"]
    headers_b = auth_headers(token_b)

    response = client.get(f"/api/v1/policy/documents/{doc['id']}", headers=headers_b)
    assert response.status_code == 404, response.text

    # Organisation B's document list must not include A's document.
    response = client.get("/api/v1/policy/documents", headers=headers_b)
    assert response.status_code == 200, response.text
    assert all(d["id"] != doc["id"] for d in response.json())


# ---------------------------------------------------------------------------
# Review history / audit
# ---------------------------------------------------------------------------


def test_review_preserves_original_and_correction(
    client: TestClient, material_workspace
) -> None:
    workspace = material_workspace(role=None)
    headers = workspace["headers"]

    doc = client.post(
        "/api/v1/policy/documents", json=_document_payload(14), headers=headers
    ).json()
    extraction = client.post(
        "/api/v1/policy/extractions",
        json={**_extraction_payload(), "document_id": doc["id"]},
        headers=headers,
    ).json()
    extraction_id = extraction["id"]

    client.post(
        f"/api/v1/policy/extractions/{extraction_id}/review",
        json={
            "decision": "rejected",
            "decision_reason": "Clause reference does not match gazette.",
            "corrected_data": {
                "clauses": [
                    {
                        "clause_reference": "4(2)",
                        "clause_type": "OBLIGATION",
                        "clause_text": "Corrected clause text.",
                    }
                ]
            },
        },
        headers=headers,
    )

    response = client.get(
        f"/api/v1/policy/extractions/{extraction_id}/reviews", headers=headers
    )
    assert response.status_code == 200, response.text
    reviews = response.json()
    assert len(reviews) == 1
    assert reviews[0]["decision"] == "rejected"
    assert reviews[0]["decision_reason"] == "Clause reference does not match gazette."
    # Original extraction output preserved.
    assert (
        reviews[0]["original_data_snapshot"] == _extraction_payload()["candidate_data"]
    )
