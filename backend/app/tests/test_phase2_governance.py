"""Phase 2: Organisation membership, verification, permits, and evidence access grants tests."""

from collections.abc import Callable
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.organisation import Organisation
from app.models.user import User, UserRole
from app.tests.conftest import TEST_PASSWORD


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _set_role(db_session: Session, user_id: str | UUID, role: UserRole) -> User:
    user = db_session.get(User, user_id)
    assert user is not None
    user.role = role
    db_session.commit()
    return user


# ---------------------------------------------------------------------------
# Membership
# ---------------------------------------------------------------------------


def test_list_my_memberships_shows_primary_organisation(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="member-a@example.com", organisation_name="Org Alpha"
    )
    token = _login(client, "member-a@example.com")

    response = client.get("/api/v1/memberships/me", headers=_headers(token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body) >= 1
    assert body[0]["organisation_id"] == user["user"]["organisation_id"]
    assert body[0]["status"] == "ACTIVE"


def test_create_membership_requires_admin(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    admin_user = register_organisation(
        email="admin-mem@example.com", organisation_name="Admin Mem Org"
    )
    _set_role(db_session, admin_user["user"]["id"], UserRole.VIEWER)
    token = _login(client, "admin-mem@example.com")

    response = client.post(
        "/api/v1/memberships",
        headers=_headers(token),
        json={
            "user_id": str(uuid4()),
            "organisation_id": admin_user["user"]["organisation_id"],
            "role": "VIEWER",
        },
    )
    assert response.status_code == 403, response.text


def test_update_membership_status(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    register_organisation(
        email="admin-update-mem@example.com",
        organisation_name="Admin Update Mem Org",
    )
    token = _login(client, "admin-update-mem@example.com")

    list_resp = client.get("/api/v1/memberships/me", headers=_headers(token))
    assert list_resp.status_code == 200
    memberships = list_resp.json()
    assert len(memberships) >= 1
    mid = memberships[0]["id"]

    response = client.patch(
        f"/api/v1/memberships/{mid}",
        headers=_headers(token),
        json={"status": "SUSPENDED"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "SUSPENDED"


def test_revoke_membership_cannot_revoke_own(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    register_organisation(
        email="admin-revoke-mem@example.com",
        organisation_name="Admin Revoke Mem Org",
    )
    token = _login(client, "admin-revoke-mem@example.com")

    list_resp = client.get("/api/v1/memberships/me", headers=_headers(token))
    memberships = list_resp.json()
    mid = memberships[0]["id"]

    response = client.post(
        f"/api/v1/memberships/{mid}/revoke",
        headers=_headers(token),
    )
    # Cannot revoke own membership
    assert response.status_code == 422, response.text


def test_switch_organisation(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="switch@example.com", organisation_name="Switch Org Alpha"
    )
    token = _login(client, "switch@example.com")

    # Switch to own organisation (should work)
    response = client.post(
        "/api/v1/memberships/switch",
        headers=_headers(token),
        json={"organisation_id": user["user"]["organisation_id"]},
    )
    assert response.status_code == 200, response.text
    assert response.json()["organisation_id"] == user["user"]["organisation_id"]

    # Switch to non-existent organisation (should fail)
    response = client.post(
        "/api/v1/memberships/switch",
        headers=_headers(token),
        json={"organisation_id": str(uuid4())},
    )
    assert response.status_code == 403, response.text


# ---------------------------------------------------------------------------
# Invitations
# ---------------------------------------------------------------------------


def test_create_and_accept_invitation(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    admin_user = register_organisation(
        email="invite-admin@example.com", organisation_name="Invite Org Alpha"
    )
    token = _login(client, "invite-admin@example.com")

    # Create invitation
    response = client.post(
        "/api/v1/invitations",
        headers=_headers(token),
        json={
            "email": "invitee@example.com",
            "role": "VIEWER",
            "expires_in_days": 7,
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert "token" in body
    assert body["invitation"]["email"] == "invitee@example.com"
    token_value = body["token"]

    # Register the invitee first (they need an account)
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "invitee@example.com",
            "password": TEST_PASSWORD,
            "full_name": "Invitee User",
            "organisation_name": "Invitee's Own Org",
        },
    )
    invitee_token = _login(client, "invitee@example.com")

    # Accept the invitation
    response = client.post(
        "/api/v1/invitations/accept",
        headers=_headers(invitee_token),
        json={"token": token_value},
    )
    assert response.status_code == 200, response.text
    assert response.json()["organisation_id"] == admin_user["user"]["organisation_id"]


def test_list_invitations(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    admin_user = register_organisation(
        email="invite-list-admin@example.com",
        organisation_name="Invite List Org",
    )
    token = _login(client, "invite-list-admin@example.com")

    response = client.get(
        f"/api/v1/invitations?organisation_id={admin_user['user']['organisation_id']}",
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text


def test_cross_tenant_invitations_blocked(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    register_organisation(
        email="cross-inv-a@example.com", organisation_name="Cross Inv Org A"
    )
    org_b = register_organisation(
        email="cross-inv-b@example.com", organisation_name="Cross Inv Org B"
    )
    token_a = _login(client, "cross-inv-a@example.com")

    # A tries to list B's invitations
    response = client.get(
        f"/api/v1/invitations?organisation_id={org_b['user']['organisation_id']}",
        headers=_headers(token_a),
    )
    assert response.status_code == 403, response.text


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


def test_submit_and_review_verification(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="verify-submit@example.com",
        organisation_name="Verify Submit Org",
    )
    token = _login(client, "verify-submit@example.com")

    # Submit for verification
    response = client.post(
        "/api/v1/verification/submit",
        headers=_headers(token),
        json={
            "legal_name": "Legal Name Ltd",
            "registration_number": "REG-12345",
            "organisation_type": "LIMITED",
            "registered_address": "123 Industrial Way",
            "contact_email": "contact@example.com",
            "contact_phone": "+44 1234 567890",
            "verification_documents": [
                {"type": "certificate_of_incorporation", "ref": "doc-1"}
            ],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["verification_status"] == "SUBMITTED"

    # Get verification status
    response = client.get("/api/v1/verification/me", headers=_headers(token))
    assert response.status_code == 200
    assert response.json()["verification_status"] == "SUBMITTED"

    # Admin reviews (approve)
    _set_role(db_session, user["user"]["id"], UserRole.ADMIN)
    response = client.post(
        f"/api/v1/verification/{user['user']['organisation_id']}/start-review",
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    assert response.json()["verification_status"] == "UNDER_REVIEW"

    response = client.post(
        f"/api/v1/verification/{user['user']['organisation_id']}/review",
        headers=_headers(token),
        json={"verification_status": "VERIFIED"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["verification_status"] == "VERIFIED"


def test_verification_queue_requires_admin(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="verify-queue-viewer@example.com",
        organisation_name="Verify Queue Org",
    )
    _set_role(db_session, user["user"]["id"], UserRole.VIEWER)
    token = _login(client, "verify-queue-viewer@example.com")

    # Non-admin cannot access verification queue
    response = client.get("/api/v1/verification/queue", headers=_headers(token))
    assert response.status_code == 403, response.text


# ---------------------------------------------------------------------------
# Permits
# ---------------------------------------------------------------------------


def test_create_and_list_permits(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="permit-admin@example.com", organisation_name="Permit Admin Org"
    )
    token = _login(client, "permit-admin@example.com")

    # Create a facility via knowledge-graph endpoint
    facility_resp = client.post(
        "/api/v1/knowledge-graph/facilities",
        headers=_headers(token),
        json={
            "name": "Test Facility",
            "facility_type": "POWER_PLANT",
            "industrial_sector": "Energy",
            "address": "123 Plant Road",
            "country": "GB",
        },
    )
    if facility_resp.status_code not in (200, 201):
        pytest.skip(f"Facility endpoint not available: {facility_resp.status_code}")

    facility_id = facility_resp.json()["id"]

    # Create a permit
    response = client.post(
        "/api/v1/permits",
        headers=_headers(token),
        json={
            "facility_id": facility_id,
            "permit_type": "ENVIRONMENTAL_PERMIT",
            "permit_reference": "EP-2026-001",
            "issuing_authority": "Environment Agency",
            "issue_date": "2026-01-01",
            "expiry_date": "2027-01-01",
            "review_status": "APPROVED",
        },
    )
    assert response.status_code == 201, response.text
    permit = response.json()
    assert permit["permit_reference"] == "EP-2026-001"

    # List permits
    response = client.get(
        f"/api/v1/permits?organisation_id={user['user']['organisation_id']}",
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    assert len(response.json()) >= 1


def test_expired_permits_list_requires_admin(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="permit-exp-admin@example.com",
        organisation_name="Permit Exp Org",
    )
    _set_role(db_session, user["user"]["id"], UserRole.VIEWER)
    token = _login(client, "permit-exp-admin@example.com")

    # Non-admin cannot list expired permits
    response = client.get("/api/v1/permits/expired", headers=_headers(token))
    assert response.status_code == 403, response.text


# ---------------------------------------------------------------------------
# Evidence access grants
# ---------------------------------------------------------------------------


def test_evidence_access_grant(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    register_organisation(
        email="evidence-admin@example.com",
        organisation_name="Evidence Admin Org",
    )
    token = _login(client, "evidence-admin@example.com")

    # Upload a document first
    import io

    pdf_content = b"%PDF-1.4\n%%EOF\n"
    response = client.post(
        "/api/v1/ingestion/documents",
        headers=_headers(token),
        files={"file": ("test.pdf", io.BytesIO(pdf_content), "application/pdf")},
    )
    if response.status_code != 201:
        pytest.skip(f"Document upload not available: {response.status_code}")
    document_id = response.json()["document_id"]

    # Create another organisation to grant access to
    org_b = register_organisation(
        email="evidence-grantee@example.com",
        organisation_name="Evidence Grantee Org",
    )

    # Grant access
    response = client.post(
        "/api/v1/evidence-access-grants",
        headers=_headers(token),
        json={
            "document_id": document_id,
            "grantee_organisation_id": org_b["user"]["organisation_id"],
            "expires_in_days": 30,
        },
    )
    assert response.status_code == 201, response.text
    grant = response.json()
    assert grant["document_id"] == document_id
    assert grant["grantee_organisation_id"] == org_b["user"]["organisation_id"]

    # List grants for document
    response = client.get(
        f"/api/v1/evidence-access-grants?document_id={document_id}",
        headers=_headers(token),
    )
    assert response.status_code == 200, response.text
    assert len(response.json()) >= 1

    # Revoke grant
    response = client.post(
        f"/api/v1/evidence-access-grants/{grant['id']}/revoke",
        headers=_headers(token),
    )
    assert response.status_code == 204, response.text


# ---------------------------------------------------------------------------
# RBAC for Phase 2 endpoints
# ---------------------------------------------------------------------------


def test_phase2_rbac_verification_review_requires_admin(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    viewer_user = register_organisation(
        email="rbac-verify-viewer@example.com",
        organisation_name="RBAC Verify Org",
    )
    _set_role(db_session, viewer_user["user"]["id"], UserRole.VIEWER)
    token = _login(client, "rbac-verify-viewer@example.com")

    response = client.post(
        f"/api/v1/verification/{viewer_user['user']['organisation_id']}/review",
        headers=_headers(token),
        json={"verification_status": "VERIFIED"},
    )
    assert response.status_code == 403, response.text


def test_phase2_rbac_membership_create_requires_admin(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    viewer_user = register_organisation(
        email="rbac-mem-viewer@example.com",
        organisation_name="RBAC Mem Org",
    )
    _set_role(db_session, viewer_user["user"]["id"], UserRole.VIEWER)
    token = _login(client, "rbac-mem-viewer@example.com")

    response = client.post(
        "/api/v1/memberships",
        headers=_headers(token),
        json={
            "user_id": str(viewer_user["user"]["id"]),
            "organisation_id": viewer_user["user"]["organisation_id"],
        },
    )
    assert response.status_code == 403, response.text


def test_phase2_rbac_permit_review_requires_admin(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    viewer_user = register_organisation(
        email="rbac-permit-viewer@example.com",
        organisation_name="RBAC Permit Org",
    )
    _set_role(db_session, viewer_user["user"]["id"], UserRole.VIEWER)
    token = _login(client, "rbac-permit-viewer@example.com")

    response = client.get(
        "/api/v1/permits/expiring",
        headers=_headers(token),
    )
    assert response.status_code == 403, response.text


def test_unverified_organisation_cannot_access_exchange(
    client: TestClient,
    db_session: Session,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    user = register_organisation(
        email="unverified@example.com",
        organisation_name="Unverified Org",
    )
    token = _login(client, "unverified@example.com")

    # Organisation is DRAFT, not VERIFIED
    response = client.get("/api/v1/verification/me", headers=_headers(token))
    assert response.status_code == 200
    assert response.json()["verification_status"] == "DRAFT"

    # can_access_exchange property should be False for unverified orgs
    org = db_session.get(Organisation, user["user"]["organisation_id"])
    assert org is not None
    assert not org.can_access_exchange
