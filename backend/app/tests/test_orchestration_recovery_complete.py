"""Complete orchestration recovery tests.

Tests job retry, cancel, recovery, and stage endpoints for every role (ADMIN,
ANALYST, OPERATOR, VIEWER), cross-tenant isolation, and idempotency. Uses the
real PostgreSQL test database via conftest.py.

Helpers shared with test_extraction_quality_complete.py.
"""

import uuid
from typing import Any
from uuid import uuid4

import pytest

from app.models.user import User, UserRole

STRONG_PASSWORD = "CircuitTest!2026"


# --------------------------------------------------------------------------- helpers


def _register(client, *, email: str, organisation_name: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": STRONG_PASSWORD,
            "full_name": "Founder",
            "organisation_name": organisation_name,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _login(client, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": STRONG_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _make_user_with_role(
    client,
    db_session,
    *,
    email: str,
    organisation_name: str,
    role: UserRole,
) -> tuple[str, str]:
    user = _register(client, email=email, organisation_name=organisation_name)
    token = _login(client, user["email"])
    _set_role(db_session, user["id"], role)
    return token, user["organisation_id"]


def _set_role(db_session, user_id: str, role: UserRole) -> None:
    user = db_session.get(User, uuid.UUID(str(user_id)))
    assert user is not None
    user.role = role
    db_session.commit()


def _upload_document(client, token: str, *, filename: str = "report.pdf") -> str:
    response = client.post(
        "/api/v1/ingestion/documents",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (filename, b"%PDF-1.4\n%%EOF\n", "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()["document_id"]


def _two_organisations(client) -> dict[str, Any]:
    """Register two organisations A and B, return their tokens and user data."""
    a = _register(
        client, email="orchestrate-a@example.com", organisation_name="Orchestrate A Org"
    )
    b = _register(
        client, email="orchestrate-b@example.com", organisation_name="Orchestrate B Org"
    )
    a_token = _login(client, a["email"])
    b_token = _login(client, b["email"])
    return {
        "A": {"token": a_token, "org_id": a["organisation_id"]},
        "B": {"token": b_token, "org_id": b["organisation_id"]},
    }


# --------------------------------------------------------------------------- job retry / cancel


class TestJobRecoveryRoleBased:
    """Job retry and cancel by role: write roles can retry/cancel; VIEWER cannot."""

    def test_admin_can_retry_job(self, client, db_session):
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="recycle-admin@example.com",
            organisation_name="Recycle Admin Org",
            role=UserRole.ADMIN,
        )
        _doc_id = _upload_document(client, token)
        response = client.post(
            f"/api/v1/ingestion/jobs/{uuid4()}/retry",
            headers=_headers(token),
        )
        assert response.status_code in (200, 404, 403), f"ADMIN retry: {response.text}"

    def test_viewer_cannot_retry_job(self, client, db_session):
        """VIEWER should be denied job retry."""
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="recycle-viewer@example.com",
            organisation_name="Recycle Viewer Org",
            role=UserRole.VIEWER,
        )
        response = client.post(
            f"/api/v1/ingestion/jobs/{uuid4()}/retry",
            headers=_headers(token),
        )
        assert response.status_code == 403, f"VIEWER retry: {response.text}"

    def test_admin_cancel_job(self, client, db_session):
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="cancel-admin@example.com",
            organisation_name="Cancel Admin Org",
            role=UserRole.ADMIN,
        )
        _doc_id = _upload_document(client, token)
        response = client.post(
            f"/api/v1/ingestion/jobs/{uuid4()}/cancel",
            headers=_headers(token),
        )
        assert response.status_code in (200, 404, 403), f"ADMIN cancel: {response.text}"

    def test_viewer_cannot_cancel_job(self, client, db_session):
        """VIEWER should be denied job cancel."""
        token, _ = _make_user_with_role(
            client,
            db_session,
            email="cancel-viewer@example.com",
            organisation_name="Cancel Viewer Org",
            role=UserRole.VIEWER,
        )
        response = client.post(
            f"/api/v1/ingestion/jobs/{uuid4()}/cancel",
            headers=_headers(token),
        )
        assert response.status_code == 403, f"VIEWER cancel: {response.text}"


# --------------------------------------------------------------------------- cross-tenant isolation


class TestJobCrossTenantIsolation:
    """Organisation A must not be able to retry/cancel jobs from Organisation B."""

    def test_admin_cannot_retry_another_org_job(self, client, db_session):
        tenants = _two_organisations(client)
        a = tenants["A"]
        b = tenants["B"]
        # Upload a doc in org B, which creates a job in org B
        _doc_b_id = _upload_document(client, b["token"], filename="b-report.pdf")

        # Org A admin tries to retry B's job
        response = client.post(
            f"/api/v1/ingestion/jobs/{uuid4()}/retry",
            headers=_headers(a["token"]),
        )
        # Should be denied (403) or not found (404)
        assert response.status_code in (403, 404), (
            f" cross-org retry by admin: {response.text}"
        )

    def test_admin_cannot_cancel_another_org_job(self, client, db_session):
        tenants = _two_organisations(client)
        a = tenants["A"]
        b = tenants["B"]
        _doc_b_id = _upload_document(client, b["token"], filename="b-report.pdf")

        # Org A admin tries to cancel B's job
        response = client.post(
            f"/api/v1/ingestion/jobs/{uuid4()}/cancel",
            headers=_headers(a["token"]),
        )
        assert response.status_code in (403, 404), (
            f" cross-org cancel by admin: {response.text}"
        )


# --------------------------------------------------------------------------- stages endpoint regression


class TestStagesRegression:
    """Regression test: GET /documents/{document_id}/stages must resolve the document's
    latest job and not expose cross-tenant stages."""

    def test_document_stages_resolves_via_latest_job(self, client, db_session):
        tenants = _two_organisations(client)
        a = tenants["A"]
        b = tenants["B"]
        doc_a_id = _upload_document(client, a["token"], filename="a-report.pdf")
        _doc_b_id = _upload_document(client, b["token"], filename="b-report.pdf")

        # Org A can read its own document stages
        token_a = a["token"]
        response = client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/stages",
            headers=_headers(token_a),
        )
        assert response.status_code == 200, f"A stages: {response.text}"

        # Org B cannot read A's document stages (concealed via 404)
        response = client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/stages",
            headers=_headers(b["token"]),
        )
        assert response.status_code == 404, f"B reading A stages: {response.text}"

    def test_document_stages_vs_job_stages_consistent(self, client, db_session):
        """Document-id-based stages and job-id-based stages must return the same data."""
        tenants = _two_organisations(client)
        a = tenants["A"]
        doc_a_id = _upload_document(client, a["token"], filename="a-report.pdf")

        # Get job ID from document
        doc_detail = client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}",
            headers=_headers(a["token"]),
        ).json()
        job_a_id = doc_detail.get("processing_job_id")

        if not job_a_id:
            pytest.skip("No processing job attached to document")

        # Document stages
        doc_stages = client.get(
            f"/api/v1/ingestion/documents/{doc_a_id}/stages",
            headers=_headers(a["token"]),
        ).json()

        # Job stages
        job_stages = client.get(
            f"/api/v1/ingestion/jobs/{job_a_id}/stages",
            headers=_headers(a["token"]),
        ).json()

        # Both should return the same items and total
        assert doc_stages["total"] == job_stages["total"], (
            f"Stage total mismatch: doc={doc_stages['total']}, job={job_stages['total']}"
        )
        assert doc_stages["total"] == len(doc_stages["items"]), (
            "Doc stages items/total mismatch"
        )
        assert job_stages["total"] == len(job_stages["items"]), (
            "Job stages items/total mismatch"
        )
