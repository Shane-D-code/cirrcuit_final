from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import REFRESH_COOKIE_NAME, hash_refresh_token, verify_password
from app.models.audit_event import AuditEvent
from app.models.organisation import Organisation
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole
from app.tests.conftest import TEST_PASSWORD


def _login_payload(email: str, password: str = TEST_PASSWORD) -> dict[str, str]:
    return {"email": email, "password": password}


def test_registration_creates_organisation_admin_and_hashes_password(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    result = register_organisation(
        email="Founder@Example.com",
        organisation_name="Northwind Circular",
        full_name="  Ada Lovelace  ",
    )
    user_body = result["user"]

    assert user_body["email"] == "founder@example.com"
    assert user_body["full_name"] == "Ada Lovelace"
    assert user_body["role"] == UserRole.ADMIN.value
    assert user_body["is_active"] is True
    assert user_body["is_verified"] is False
    assert "password" not in user_body
    assert "password_hash" not in user_body
    assert user_body["organisation_id"]

    user = db_session.scalar(select(User).where(User.email == "founder@example.com"))
    assert user is not None
    assert user.password_hash != TEST_PASSWORD
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(TEST_PASSWORD, user.password_hash)

    organisation = db_session.get(Organisation, user.organisation_id)
    assert organisation is not None
    assert organisation.name == "Northwind Circular"
    assert organisation.slug == "northwind-circular"

    audit_event = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.action == "auth.registered",
            AuditEvent.entity_id == user.id,
        )
    )
    assert audit_event is not None
    assert audit_event.entity_id == user.id


def test_duplicate_registration_is_rejected_without_creating_another_organisation(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    first = register_organisation(email="duplicate@example.com")
    organisation_count_before = db_session.scalar(
        select(func.count()).select_from(Organisation)
    )

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "DUPLICATE@example.com",
            "password": TEST_PASSWORD,
            "full_name": "Another Founder",
            "organisation_name": "Another Works",
        },
    )

    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "email_already_registered"
    assert first["user"]["email"] == "duplicate@example.com"
    organisation_count_after = db_session.scalar(
        select(func.count()).select_from(Organisation)
    )
    assert organisation_count_after == organisation_count_before


def test_registration_rejects_invalid_email_without_echoing_password(
    client: TestClient,
) -> None:
    secret_password = "VerySecretPassword!123"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": secret_password,
            "full_name": "Invalid Email",
            "organisation_name": "Invalid Works",
        },
    )

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["details"]
    assert secret_password not in response.text
    assert "input" not in body["error"]["details"][0]


def test_registration_enforces_password_policy_and_rejects_role_injection(
    client: TestClient,
) -> None:
    weak = client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@example.com",
            "password": "onlylowercase",
            "full_name": "Weak Password",
            "organisation_name": "Weak Works",
        },
    )
    role_injection = client.post(
        "/api/v1/auth/register",
        json={
            "email": "inject@example.com",
            "password": TEST_PASSWORD,
            "full_name": "Role Injection",
            "organisation_name": "Inject Works",
            "role": "ADMIN",
        },
    )

    assert weak.status_code == 422
    assert weak.json()["error"]["code"] == "validation_error"
    assert role_injection.status_code == 422
    assert role_injection.json()["error"]["code"] == "validation_error"


def test_duplicate_organisation_names_receive_unique_slugs(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    first = register_organisation(organisation_name="Shared Name")
    second = register_organisation(organisation_name="Shared Name")

    from app.db.tenant import set_tenant_context

    set_tenant_context(db_session, first["user"]["organisation_id"])
    first_org = db_session.get(Organisation, first["user"]["organisation_id"])
    set_tenant_context(db_session, second["user"]["organisation_id"])
    second_org = db_session.get(Organisation, second["user"]["organisation_id"])
    assert first_org is not None and second_org is not None
    assert first_org.slug == "shared-name"
    assert second_org.slug.startswith("shared-name-")
    assert first_org.slug != second_org.slug


def test_login_succeeds_with_valid_credentials_and_sets_secure_cookie_flags(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    account = register_organisation(email="Login@Example.com")

    response = client.post(
        "/api/v1/auth/login",
        json=_login_payload("login@example.com"),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in"] == 15 * 60
    assert body["user"]["id"] == account["user"]["id"]

    set_cookie = response.headers["set-cookie"].lower()
    assert f"{REFRESH_COOKIE_NAME}=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=/api/v1/auth" in set_cookie

    raw_refresh_token = response.cookies.get(REFRESH_COOKIE_NAME)
    assert raw_refresh_token
    stored_refresh = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(raw_refresh_token)
        )
    )
    assert stored_refresh is not None
    assert stored_refresh.token_hash != raw_refresh_token
    assert len(stored_refresh.token_hash) == 64

    user = db_session.get(User, account["user"]["id"])
    assert user is not None
    assert user.last_login_at is not None


def test_login_rejects_invalid_credentials_with_generic_error(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> None:
    register_organisation(email="known@example.com")

    wrong_password = client.post(
        "/api/v1/auth/login",
        json=_login_payload("known@example.com", "WrongPassword!2026"),
    )
    unknown_email = client.post(
        "/api/v1/auth/login",
        json=_login_payload("unknown@example.com"),
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json()["error"]["code"] == "invalid_credentials"
    assert unknown_email.json()["error"]["code"] == "invalid_credentials"
    assert (
        wrong_password.json()["error"]["message"]
        == unknown_email.json()["error"]["message"]
    )
    assert "set-cookie" not in wrong_password.headers
    assert "set-cookie" not in unknown_email.headers


def test_login_rejects_inactive_user(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    account = register_organisation(email="inactive@example.com")
    user = db_session.get(User, account["user"]["id"])
    assert user is not None
    user.is_active = False
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login", json=_login_payload("inactive@example.com")
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_access_token_authenticates_protected_endpoints(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    account = register_organisation(email="protected@example.com")
    session_body = login("protected@example.com")
    headers = auth_headers(session_body["access_token"])

    auth_me = client.get("/api/v1/auth/me", headers=headers)
    users_me = client.get("/api/v1/users/me", headers=headers)

    assert auth_me.status_code == 200
    assert auth_me.json()["id"] == account["user"]["id"]
    assert users_me.status_code == 200
    assert users_me.json()["email"] == "protected@example.com"


def test_protected_endpoints_reject_missing_malformed_tampered_and_expired_tokens(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    account = register_organisation(email="tokens@example.com")
    session_body = login("tokens@example.com")
    valid_token = session_body["access_token"]

    missing = client.get("/api/v1/users/me")
    malformed = client.get("/api/v1/users/me", headers=auth_headers("not-a-jwt"))
    tampered = client.get("/api/v1/users/me", headers=auth_headers(f"{valid_token}x"))

    settings = get_settings()
    now = datetime.now(UTC)
    expired_token = jwt.encode(
        {
            "sub": account["user"]["id"],
            "org": account["user"]["organisation_id"],
            "role": UserRole.ADMIN.value,
            "type": "access",
            "jti": uuid4().hex,
            "iat": int((now - timedelta(hours=1)).timestamp()),
            "exp": int((now - timedelta(minutes=1)).timestamp()),
            "iss": "circuit",
            "aud": "circuit-api",
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    expired = client.get("/api/v1/users/me", headers=auth_headers(expired_token))

    wrong_type_token = jwt.encode(
        {
            "sub": account["user"]["id"],
            "org": account["user"]["organisation_id"],
            "role": UserRole.ADMIN.value,
            "type": "refresh",
            "jti": uuid4().hex,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
            "iss": "circuit",
            "aud": "circuit-api",
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    wrong_type = client.get("/api/v1/users/me", headers=auth_headers(wrong_type_token))

    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "authentication_required"
    assert missing.headers["www-authenticate"] == "Bearer"
    assert malformed.status_code == 401
    assert malformed.json()["error"]["code"] == "invalid_token"
    assert tampered.status_code == 401
    assert tampered.json()["error"]["code"] == "invalid_token"
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "token_expired"
    assert wrong_type.status_code == 401
    assert wrong_type.json()["error"]["code"] == "invalid_token"


def test_refresh_token_rotation_revokes_previous_token_and_reuse_revokes_family(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    register_organisation(email="rotate@example.com")
    login_response = client.post(
        "/api/v1/auth/login", json=_login_payload("rotate@example.com")
    )
    assert login_response.status_code == 200
    old_access_token = login_response.json()["access_token"]
    old_refresh_token = login_response.cookies.get(REFRESH_COOKIE_NAME)
    assert old_refresh_token

    refresh_response = client.post("/api/v1/auth/refresh")

    assert refresh_response.status_code == 200
    rotated = refresh_response.json()
    new_refresh_token = refresh_response.cookies.get(REFRESH_COOKIE_NAME)
    assert new_refresh_token
    assert new_refresh_token != old_refresh_token
    assert rotated["access_token"] != old_access_token
    assert rotated["user"]["email"] == "rotate@example.com"

    old_row = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(old_refresh_token)
        )
    )
    new_row = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(new_refresh_token)
        )
    )
    assert old_row is not None and new_row is not None
    assert old_row.id != new_row.id
    assert old_row.family_id == new_row.family_id
    assert old_row.revoked_at is not None
    assert old_row.replaced_by_id == new_row.id
    assert new_row.revoked_at is None
    assert old_row.token_hash != old_refresh_token
    assert new_row.token_hash != new_refresh_token

    # Present the rotated-out token again. This is treated as reuse and revokes the family.
    client.cookies.clear()
    reuse_response = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{REFRESH_COOKIE_NAME}={old_refresh_token}"},
    )
    assert reuse_response.status_code == 401
    assert reuse_response.json()["error"]["code"] == "refresh_token_reused"

    db_session.expire_all()
    new_row_after_reuse = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(new_refresh_token)
        )
    )
    assert new_row_after_reuse is not None
    assert new_row_after_reuse.revoked_at is not None

    new_token_after_reuse = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{REFRESH_COOKIE_NAME}={new_refresh_token}"},
    )
    assert new_token_after_reuse.status_code == 401
    assert new_token_after_reuse.json()["error"]["code"] == "refresh_token_reused"

    reuse_audit = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.action == "auth.refresh_token_reuse_detected"
        )
    )
    assert reuse_audit is not None


def test_refresh_rejects_missing_and_unknown_tokens(client: TestClient) -> None:
    missing = client.post("/api/v1/auth/refresh")
    unknown = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{REFRESH_COOKIE_NAME}=not-a-real-token"},
    )

    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "invalid_refresh_token"
    assert unknown.status_code == 401
    assert unknown.json()["error"]["code"] == "invalid_refresh_token"


def test_logout_revokes_refresh_token_and_clears_cookie(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    db_session: Session,
) -> None:
    register_organisation(email="logout@example.com")
    login_response = client.post(
        "/api/v1/auth/login", json=_login_payload("logout@example.com")
    )
    assert login_response.status_code == 200
    raw_refresh_token = login_response.cookies.get(REFRESH_COOKIE_NAME)
    assert raw_refresh_token

    logout_response = client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 204
    assert "max-age=0" in logout_response.headers["set-cookie"].lower()

    row = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(raw_refresh_token)
        )
    )
    assert row is not None
    assert row.revoked_at is not None

    client.cookies.clear()
    refresh_after_logout = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{REFRESH_COOKIE_NAME}={raw_refresh_token}"},
    )
    assert refresh_after_logout.status_code == 401
    assert refresh_after_logout.json()["error"]["code"] == "refresh_token_reused"

    second_logout = client.post(
        "/api/v1/auth/logout",
        headers={"Cookie": f"{REFRESH_COOKIE_NAME}={raw_refresh_token}"},
    )
    assert second_logout.status_code == 204

    logout_audit = db_session.scalar(
        select(AuditEvent).where(AuditEvent.action == "auth.logout")
    )
    assert logout_audit is not None
