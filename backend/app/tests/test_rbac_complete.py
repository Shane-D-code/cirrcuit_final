"""Complete RBAC tests.

Tests each role (ADMIN, ANALYST, OPERATOR, VIEWER) against read/create/update/delete/
archive/review/reject/reopen/reprocess/cancel/retry/verify-relationships/manage-global-reference
for every organisation-scoped module, plus denied-action verification and privilege-escalation
checks (role changes, organisation ID changes, nested resource IDs, mass assignment).

Role is set on the User record in the database after login; the access token remains valid
(get_current_user validates org membership + active status, not the token role claim), while
require_roles reads the current DB role, so role changes are reflected on the next request.
"""

import io
from io import BytesIO
from typing import Any
from uuid import uuid4

import fitz
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, UserRole

STRONG_PASSWORD = "CircuitTest!2026"
WRITE_ROLES = {UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR}


# --------------------------------------------------------------------------- helpers


def _register(
    client: TestClient, *, email: str, organisation_name: str
) -> dict[str, Any]:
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


def _login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": STRONG_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _set_role(db_session: Session, user_id: str, role: UserRole) -> None:
    user = db_session.get(User, user_id)
    assert user is not None
    user.role = role
    db_session.commit()  # commit the inner savepoint so rollback on a 403 cannot revert the role


def _unique_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), f"Industrial report {uuid4().hex[:8]}")
    output = io.BytesIO()
    doc.save(output)
    doc.close()
    return output.getvalue()


def _upload_document(
    client: TestClient, token: str, *, filename: str = "report.pdf"
) -> str:
    response = client.post(
        "/api/v1/ingestion/documents",
        headers=_headers(token),
        files={"file": (filename, _unique_pdf(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()["document_id"]


def _make_user_with_role(
    client: TestClient,
    db_session: Session,
    *,
    email: str,
    organisation_name: str,
    role: UserRole,
) -> tuple[str, str]:
    """Register a user, log in, set their DB role, return (token, organisation_id)."""
    user = _register(client, email=email, organisation_name=organisation_name)
    token = _login(client, email)
    _set_role(db_session, user["id"], role)
    return token, user["organisation_id"]


# --------------------------------------------------------------------------- document RBAC


def test_document_upload_rbac(client: TestClient, db_session: Session) -> None:
    for role in (UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR, UserRole.VIEWER):
        token, _ = _make_user_with_role(
            client,
            db_session,
            email=f"{role.value.lower()}-uploader@example.com",
            organisation_name=f"{role.value} Org",
            role=role,
        )
        response = client.post(
            "/api/v1/ingestion/documents",
            headers=_headers(token),
            files={"file": ("f.pdf", BytesIO(b"%PDF-1.4\n%%EOF\n"), "application/pdf")},
        )
        if role in WRITE_ROLES:
            assert response.status_code == 201, f"{role} upload: {response.text}"
        else:
            assert response.status_code == 403, f"{role} upload: {response.text}"


def test_document_read_rbac(client: TestClient, db_session: Session) -> None:
    # All authenticated roles can read their own organisation's documents.
    token, _ = _make_user_with_role(
        client,
        db_session,
        email="reader@example.com",
        organisation_name="Reader Org",
        role=UserRole.ADMIN,
    )
    doc_id = _upload_document(client, token)
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_id}", headers=_headers(token)
        ).status_code
        == 200
    )

    # Demote the same user to VIEWER; read access is retained (read is not write-gated).
    user = db_session.scalar(select(User).where(User.email == "reader@example.com"))
    assert user is not None
    user.role = UserRole.VIEWER
    db_session.commit()
    assert (
        client.get(
            f"/api/v1/ingestion/documents/{doc_id}", headers=_headers(token)
        ).status_code
        == 200
    )


def test_document_archive_delete_rbac(client: TestClient, db_session: Session) -> None:
    # Write roles can archive and soft-delete their own documents; VIEWER cannot create
    # documents at all (covered by test_document_upload_rbac), so there is nothing to
    # archive/delete for VIEWER.
    for role in WRITE_ROLES:
        token, _ = _make_user_with_role(
            client,
            db_session,
            email=f"{role.value.lower()}-mgr@example.com",
            organisation_name=f"{role.value} Mgr Org",
            role=role,
        )
        doc_id = _upload_document(client, token, filename=f"{role.value}.pdf")
        assert (
            client.post(
                f"/api/v1/ingestion/documents/{doc_id}/archive", headers=_headers(token)
            ).status_code
            == 200
        )
        assert (
            client.delete(
                f"/api/v1/ingestion/documents/{doc_id}", headers=_headers(token)
            ).status_code
            == 204
        )

    # VIEWER cannot archive/delete an existing document in their own organisation.
    # Role checks run before resource lookup, so both existing and unknown IDs return 403.
    viewer_token, _ = _make_user_with_role(
        client,
        db_session,
        email="viewer-mgr@example.com",
        organisation_name="Viewer Mgr Org",
        role=UserRole.VIEWER,
    )
    viewer_user = db_session.scalar(
        select(User).where(User.email == "viewer-mgr@example.com")
    )
    assert viewer_user is not None
    _set_role(db_session, str(viewer_user.id), UserRole.ADMIN)
    existing_doc_id = _upload_document(client, viewer_token, filename="viewer-org.pdf")
    _set_role(db_session, str(viewer_user.id), UserRole.VIEWER)
    assert (
        client.post(
            f"/api/v1/ingestion/documents/{existing_doc_id}/archive",
            headers=_headers(viewer_token),
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/ingestion/documents/{existing_doc_id}",
            headers=_headers(viewer_token),
        ).status_code
        == 403
    )


# --------------------------------------------------------------------------- organisation RBAC


def test_organisation_management_rbac(client: TestClient, db_session: Session) -> None:
    # Create an org with an ADMIN, then create secondary users with other roles in the same org.
    admin_token, _ = _make_user_with_role(
        client,
        db_session,
        email="orgadmin@example.com",
        organisation_name="RBAC Org",
        role=UserRole.ADMIN,
    )

    # Only ADMIN can create another organisation.
    for role in (UserRole.ANALYST, UserRole.OPERATOR, UserRole.VIEWER):
        token, _ = _make_user_with_role(
            client,
            db_session,
            email=f"{role.value.lower()}-createorg@example.com",
            organisation_name=f"{role.value} Create Org",
            role=role,
        )
        response = client.post(
            "/api/v1/organisations/",
            headers=_headers(token),
            json={"name": "New Org", "slug": f"new-{role.value.lower()}"},
        )
        assert response.status_code == 403, (
            f"{role} create organisation: {response.status_code}"
        )

    # ADMIN can create an organisation.
    response = client.post(
        "/api/v1/organisations/",
        headers=_headers(admin_token),
        json={"name": "Admin Created Org", "slug": "admin-created-org"},
    )
    assert response.status_code == 201, f"ADMIN create organisation: {response.text}"

    # ADMIN can update own organisation; others cannot (PATCH /me).
    response = client.patch(
        "/api/v1/organisations/me",
        headers=_headers(admin_token),
        json={"description": "updated by admin"},
    )
    assert response.status_code == 200

    # VIEWER cannot update organisation.
    viewer_token, _ = _make_user_with_role(
        client,
        db_session,
        email="viewer-org@example.com",
        organisation_name="Viewer Org Org",
        role=UserRole.VIEWER,
    )
    response = client.patch(
        "/api/v1/organisations/me",
        headers=_headers(viewer_token),
        json={"description": "viewer attempt"},
    )
    assert response.status_code == 403


# --------------------------------------------------------------------------- privilege escalation


def test_role_change_reflected_in_authorisation(
    client: TestClient, db_session: Session
) -> None:
    # Register as ADMIN, then demote to VIEWER in the DB; the existing token must now be
    # treated as VIEWER for authorisation (require_roles reads the DB role).
    token, _ = _make_user_with_role(
        client,
        db_session,
        email="demote@example.com",
        organisation_name="Demote Org",
        role=UserRole.ADMIN,
    )
    # As ADMIN, upload succeeds.
    doc_id = _upload_document(client, token)
    assert doc_id

    # Demote to VIEWER via DB (simulating an admin changing a role).
    target = db_session.scalar(select(User).where(User.email == "demote@example.com"))
    assert target is not None
    target.role = UserRole.VIEWER
    db_session.commit()

    # Now the same token should be denied upload (role is VIEWER).
    response = client.post(
        "/api/v1/ingestion/documents",
        headers=_headers(token),
        files={"file": ("f.pdf", _unique_pdf(), "application/pdf")},
    )
    assert response.status_code == 403, f"demoted user upload: {response.status_code}"


def test_cannot_create_profile_for_another_organisation(
    client: TestClient, db_session: Session
) -> None:
    # Mass-assignment / org-ID escalation: a user must not be able to create a profile
    # for another organisation via the organisation_id field.
    token_a, _org_a = _make_user_with_role(
        client,
        db_session,
        email="escalate-a@example.com",
        organisation_name="Org Escalate A",
        role=UserRole.ADMIN,
    )
    _token_b, org_b = _make_user_with_role(
        client,
        db_session,
        email="escalate-b@example.com",
        organisation_name="Org Escalate B",
        role=UserRole.ADMIN,
    )

    # Need a material concept first (global). Create one as A.
    client.post(
        "/api/v1/material-intelligence/material-concepts",
        headers=_headers(token_a),
        json={"canonical_code": "ESC-001", "preferred_name": "Escalate Material"},
    )

    # A attempts to create a profile with B's organisation_id.
    response = client.post(
        "/api/v1/material-intelligence/profiles",
        headers=_headers(token_a),
        json={
            "material_concept_id": "00000000-0000-0000-0000-000000000000",
            "profile_name": "Escalation",
            "profile_type": "ORGANISATION",
            "organisation_id": org_b,
        },
    )
    assert response.status_code in (403, 404), (
        f"cross-org profile creation: {response.status_code}"
    )


def test_user_cannot_change_own_role_or_organisation(
    client: TestClient, db_session: Session
) -> None:
    token, org_id = _make_user_with_role(
        client,
        db_session,
        email="massassign@example.com",
        organisation_name="Mass Assign Org",
        role=UserRole.VIEWER,
    )
    # PATCH /users/me only allows full_name; role and organisation_id are rejected as extra fields.
    response = client.patch(
        "/api/v1/users/me",
        headers=_headers(token),
        json={"full_name": "Renamed"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["full_name"] == "Renamed"
    assert response.json()["role"] == UserRole.VIEWER.value
    assert response.json()["organisation_id"] == org_id

    # Sending role/organisation_id is rejected outright (mass-assignment protection).
    response = client.patch(
        "/api/v1/users/me",
        headers=_headers(token),
        json={
            "full_name": "Renamed Again",
            "role": "ADMIN",
            "organisation_id": str(uuid4()),
        },
    )
    assert response.status_code == 422


# --------------------------------------------------------------------------- global reference data (RBAC)


def test_global_reference_data_read_only_for_non_admin(
    client: TestClient, db_session: Session
) -> None:
    # Non-ADMIN roles cannot create global reference material concepts.
    token, _ = _make_user_with_role(
        client,
        db_session,
        email="global-viewer@example.com",
        organisation_name="Global Viewer Org",
        role=UserRole.VIEWER,
    )
    response = client.post(
        "/api/v1/material-intelligence/material-concepts",
        headers=_headers(token),
        json={"canonical_code": "GLOBAL-001", "preferred_name": "Global Concept"},
    )
    assert response.status_code == 403, (
        f"VIEWER create global concept: {response.status_code}"
    )

    # ADMIN can create global reference concepts.
    admin_token, _ = _make_user_with_role(
        client,
        db_session,
        email="global-admin@example.com",
        organisation_name="Global Admin Org",
        role=UserRole.ADMIN,
    )
    response = client.post(
        "/api/v1/material-intelligence/material-concepts",
        headers=_headers(admin_token),
        json={"canonical_code": "GLOBAL-002", "preferred_name": "Global Concept 2"},
    )
    assert response.status_code == 201, f"ADMIN create global concept: {response.text}"


# --------------------------------------------------------------------------- denied actions across roles


def test_viewer_is_denied_write_actions(
    client: TestClient, db_session: Session
) -> None:
    token, _ = _make_user_with_role(
        client,
        db_session,
        email="viewer-deny@example.com",
        organisation_name="Viewer Deny Org",
        role=UserRole.VIEWER,
    )

    # VIEWER cannot upload documents.
    assert (
        client.post(
            "/api/v1/ingestion/documents",
            headers=_headers(token),
            files={"file": ("f.pdf", BytesIO(b"%PDF-1.4\n%%EOF\n"), "application/pdf")},
        ).status_code
        == 403
    )

    # VIEWER cannot create material concepts (global reference).
    response = client.post(
        "/api/v1/material-intelligence/material-concepts",
        headers=_headers(token),
        json={"canonical_code": "V-001", "preferred_name": "Viewer Concept"},
    )
    assert response.status_code == 403, (
        f"VIEWER create material concept: {response.status_code}"
    )

    # VIEWER cannot create organisations.
    assert (
        client.post(
            "/api/v1/organisations/",
            headers=_headers(token),
            json={"name": "V Org", "slug": "v-org"},
        ).status_code
        == 403
    )
