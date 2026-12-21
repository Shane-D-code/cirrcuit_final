from collections.abc import Callable
from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.audit_event import AuditEvent
from app.models.user import User, UserRole
from app.tests.conftest import TEST_PASSWORD


def _login_payload(email: str) -> dict[str, str]:
    return {"email": email, "password": TEST_PASSWORD}


def test_get_and_update_current_user_profile(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
    db_session: Session,
) -> None:
    account = register_organisation(email="profile@example.com")
    session_body = login("profile@example.com")
    headers = auth_headers(session_body["access_token"])

    before = client.get("/api/v1/users/me", headers=headers)
    updated = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "  Grace Hopper  "},
    )
    after = client.get("/api/v1/users/me", headers=headers)

    assert before.status_code == 200
    assert before.json()["full_name"] == "Ada Lovelace"
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Grace Hopper"
    assert updated.json()["email"] == "profile@example.com"
    assert updated.json()["role"] == UserRole.ADMIN.value
    assert after.json()["full_name"] == "Grace Hopper"

    db_session.expire_all()
    user = db_session.get(User, UUID(account["user"]["id"]))
    assert user is not None
    assert user.full_name == "Grace Hopper"

    audit_event = db_session.scalar(
        select(AuditEvent).where(AuditEvent.action == "user.profile_updated")
    )
    assert audit_event is not None
    assert audit_event.entity_id == user.id
    assert audit_event.event_metadata == {"fields": ["full_name"]}


def test_profile_update_rejects_unauthenticated_and_privileged_fields(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    register_organisation(email="privilege@example.com")
    session_body = login("privilege@example.com")
    headers = auth_headers(session_body["access_token"])

    unauthenticated = client.patch("/api/v1/users/me", json={"full_name": "No Session"})
    role_attempt = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Still Admin", "role": "ADMIN", "organisation_id": "x"},
    )
    too_short = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "A"},
    )

    assert unauthenticated.status_code == 401
    assert unauthenticated.json()["error"]["code"] == "authentication_required"
    assert role_attempt.status_code == 422
    assert role_attempt.json()["error"]["code"] == "validation_error"
    assert too_short.status_code == 422


def test_deactivated_user_access_token_is_rejected(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
    db_session: Session,
) -> None:
    account = register_organisation(email="deactivated@example.com")
    session_body = login("deactivated@example.com")
    headers = auth_headers(session_body["access_token"])

    user = db_session.get(User, UUID(account["user"]["id"]))
    assert user is not None
    user.is_active = False
    db_session.commit()

    response = client.get("/api/v1/users/me", headers=headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_token"


def test_role_based_access_control_blocks_non_admin_mutations(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
    db_session: Session,
) -> None:
    admin_account = register_organisation(email="rbac-admin@example.com")
    admin_session = login("rbac-admin@example.com")
    admin_headers = auth_headers(admin_session["access_token"])
    organisation_id = UUID(admin_account["user"]["organisation_id"])

    viewer = User(
        organisation_id=organisation_id,
        email="rbac-viewer@example.com",
        full_name="Read Only Viewer",
        password_hash=hash_password(TEST_PASSWORD),
        role=UserRole.VIEWER,
        is_active=True,
        is_verified=True,
    )
    db_session.add(viewer)
    db_session.commit()

    client.cookies.clear()
    viewer_session = login("rbac-viewer@example.com")
    viewer_headers = auth_headers(viewer_session["access_token"])
    assert viewer_session["user"]["role"] == UserRole.VIEWER.value

    admin_create = client.post(
        "/api/v1/organisations",
        headers=admin_headers,
        json={"name": "Admin Created Org", "slug": "admin-created-org"},
    )
    viewer_create = client.post(
        "/api/v1/organisations",
        headers=viewer_headers,
        json={"name": "Viewer Created Org"},
    )
    viewer_update = client.patch(
        "/api/v1/organisations/me",
        headers=viewer_headers,
        json={"description": "Viewer should not be able to change this."},
    )
    viewer_read_org = client.get("/api/v1/organisations/me", headers=viewer_headers)
    viewer_read_profile = client.get("/api/v1/users/me", headers=viewer_headers)

    assert admin_create.status_code == 201
    assert viewer_create.status_code == 403
    assert viewer_create.json()["error"]["code"] == "insufficient_permissions"
    assert viewer_update.status_code == 403
    assert viewer_update.json()["error"]["code"] == "insufficient_permissions"
    assert viewer_read_org.status_code == 200
    assert viewer_read_profile.status_code == 200
    assert viewer_read_profile.json()["role"] == UserRole.VIEWER.value
