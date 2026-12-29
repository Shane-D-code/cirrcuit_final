"""Complete cross-tenant isolation tests.

Organisation A and Organisation B are fully independent tenants. Users in A must not be able
to read, modify, delete, or otherwise inspect any resource belonging to B, through any
identifier vector (URL path, request body, query parameter, nested resource, file download,
bulk endpoint, search, or relationship traversal).

Tenant identity is derived exclusively from the authenticated user's record/token, never from
client-supplied organisation IDs.
"""

import io
from typing import Any
from uuid import uuid4

import fitz
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

STRONG_PASSWORD = "CircuitTest!2026"


def _unique_pdf(nonce: str | None = None) -> bytes:
    """Return a valid, single-page PDF with unique content (avoids duplicate detection)."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), f"Industrial report {nonce or uuid4().hex[:8]}")
    output = io.BytesIO()
    doc.save(output)
    doc.close()
    return output.getvalue()


# --------------------------------------------------------------------------- helpers


def _register_org(
    client: TestClient,
    *,
    email: str,
    organisation_name: str,
    full_name: str = "Founder",
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": STRONG_PASSWORD,
            "full_name": full_name,
            "organisation_name": organisation_name,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": STRONG_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _upload_document(
    client: TestClient,
    token: str,
    *,
    filename: str = "report.pdf",
    mime: str = "application/pdf",
) -> str:
    response = client.post(
        "/api/v1/ingestion/documents",
        headers=_headers(token),
        files={"file": (filename, _unique_pdf(), mime)},
        data={"document_category": "industrial report"},
    )
    assert response.status_code == 201, response.text
    return response.json()["document_id"]


# --------------------------------------------------------------------------- fixture: two organisations


def _two_organisations(client: TestClient) -> dict[str, dict[str, Any]]:
    nonce = uuid4().hex[:8]
    org_a_user = _register_org(
        client,
        email=f"org-a-admin-{nonce}@example.com",
        organisation_name="Org Alpha",
        full_name="Alpha Admin",
    )
    org_b_user = _register_org(
        client,
        email=f"org-b-admin-{nonce}@example.com",
        organisation_name="Org Beta",
        full_name="Beta Admin",
    )
    token_a = _login(client, f"org-a-admin-{nonce}@example.com")
    token_b = _login(client, f"org-b-admin-{nonce}@example.com")
    return {
        "A": {
            "user": org_a_user,
            "organisation_id": org_a_user["organisation_id"],
            "token": token_a,
            "headers": _headers(token_a),
        },
        "B": {
            "user": org_b_user,
            "organisation_id": org_b_user["organisation_id"],
            "token": token_b,
            "headers": _headers(token_b),
        },
    }


# --------------------------------------------------------------------------- documents


def test_document_cross_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    tenants = _two_organisations(client)
    a, b = tenants["A"], tenants["B"]

    doc_a_id = _upload_document(client, a["token"], filename="alpha.pdf")
    doc_b_id = _upload_document(client, b["token"], filename="beta.pdf")

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}", headers=a["headers"]
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}", headers=b["headers"]
        ).status_code
        == 404
    )

    list_a = client.get("/api/v1/ingestion/documents", headers=a["headers"]).json()
    list_a_ids = [d["id"] for d in list_a.get("items", [])]
    assert doc_a_id in list_a_ids
    assert doc_b_id not in list_a_ids

    list_b = client.get("/api/v1/ingestion/documents", headers=b["headers"]).json()
    list_b_ids = [d["id"] for d in list_b.get("items", [])]
    assert doc_b_id in list_b_ids
    assert doc_a_id not in list_b_ids

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/download", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/download", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/events", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/events", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/jobs", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/jobs", headers=a["headers"]
        ).status_code
        == 404
    )


def test_document_cross_tenant_archive_delete_reprocess(client: TestClient) -> None:
    tenants = _two_organisations(client)
    a, b = tenants["A"], tenants["B"]

    doc_a_id = _upload_document(client, a["token"], filename="alpha.pdf")
    doc_b_id = _upload_document(client, b["token"], filename="beta.pdf")
    # A separate document for reprocess (reprocess is not available on a soft-deleted document).
    doc_a2_id = _upload_document(client, a["token"], filename="alpha2.pdf")

    assert (
        client.post(
            f"/api/v1/ingestion/documents/{doc_a_id}/archive", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/ingestion/documents/{doc_b_id}/archive", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.delete(
            f"/api/v1/ingestion/documents/{doc_a_id}", headers=a["headers"]
        ).status_code
        == 204
    )
    assert (
        client.delete(
            f"/api/v1/ingestion/documents/{doc_b_id}", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.post(
            f"/api/v1/ingestion/documents/{doc_a2_id}/reprocess", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/ingestion/documents/{doc_b_id}/reprocess", headers=a["headers"]
        ).status_code
        == 404
    )


def test_document_cross_tenant_extract_and_results(client: TestClient) -> None:
    tenants = _two_organisations(client)
    a, b = tenants["A"], tenants["B"]

    doc_a_id = _upload_document(client, a["token"], filename="alpha.pdf")
    doc_b_id = _upload_document(client, b["token"], filename="beta.pdf")

    assert (
        client.post(
            f"/api/v1/ingestion/documents/{doc_a_id}/extract", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/ingestion/documents/{doc_b_id}/extract", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/extraction", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/extraction", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/materials", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/materials", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/properties", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/properties", headers=a["headers"]
        ).status_code
        == 404
    )

    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/quality-findings",
            headers=a["headers"],
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_b_id}/quality-findings",
            headers=a["headers"],
        ).status_code
        == 404
    )


def test_document_cross_tenant_job_stages_retry_cancel(client: TestClient) -> None:
    tenants = _two_organisations(client)
    a, b = tenants["A"], tenants["B"]

    doc_a_id = _upload_document(client, a["token"], filename="alpha.pdf")
    _doc_b_id = _upload_document(client, b["token"], filename="beta.pdf")

    jobs_a = client.get(
        f"/api/v1/ingestion/documents/{doc_a_id}/jobs", headers=a["headers"]
    )
    assert jobs_a.status_code == 200, jobs_a.text
    job_a_id = jobs_a.json()["items"][0]["id"]
    assert (
        client.get(
            f"/api/v1/ingestion/jobs/{job_a_id}", headers=a["headers"]
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/ingestion/jobs/{job_a_id}", headers=b["headers"]
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/ingestion/jobs/{job_a_id}/retry", headers=b["headers"]
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/ingestion/jobs/{job_a_id}/cancel", headers=b["headers"]
        ).status_code
        == 404
    )

    # Document-id-based stages endpoint must resolve the document's latest job (regression)
    # and must not expose stages of another tenant's document.
    doc_stages_a = client.get(
        f"/api/v1/ingestion/documents/{doc_a_id}/stages", headers=a["headers"]
    )
    assert doc_stages_a.status_code == 200, doc_stages_a.text
    assert (
        doc_stages_a.json()
        == client.get(
            f"/api/v1/ingestion/jobs/{job_a_id}/stages", headers=a["headers"]
        ).json()
    )
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/stages", headers=b["headers"]
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/ingestion/jobs/{job_a_id}/stages", headers=b["headers"]
        ).status_code
        == 404
    )


# --------------------------------------------------------------------------- organisations


def test_organisation_cross_tenant_isolation(client: TestClient) -> None:
    tenants = _two_organisations(client)
    a, b = tenants["A"], tenants["B"]

    assert (
        client.get("/api/v1/organisations/me", headers=a["headers"]).status_code == 200
    )
    assert (
        client.get(
            f"/api/v1/organisations/{b['organisation_id']}", headers=a["headers"]
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/organisations/{b['organisation_id']}", headers=b["headers"]
        ).status_code
        == 200
    )


# --------------------------------------------------------------------------- unauthenticated cross-tenant


def test_unauthenticated_requests_are_rejected(client: TestClient) -> None:
    endpoints = [
        ("GET", "/api/v1/ingestion/documents"),
        ("GET", "/api/v1/organisations/me"),
        ("GET", "/api/v1/auth/me"),
    ]
    for method, path in endpoints:
        response = getattr(client, method.lower())(path)
        assert response.status_code == 401, f"{method} {path} -> {response.status_code}"
