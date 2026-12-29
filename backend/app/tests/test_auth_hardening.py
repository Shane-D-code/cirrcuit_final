"""Authentication hardening tests.

Covers registration, login, refresh, logout, /me and the authentication
architecture (cookie flags, token claims, password hashing, CORS, error
envelopes) against the real FastAPI app and real PostgreSQL test database.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import REFRESH_COOKIE_NAME, hash_refresh_token, verify_password
from app.db.session import engine
from app.models.audit_event import AuditEvent
from app.models.organisation import Organisation
from app.models.refresh_token import RefreshToken
from app.models.user import User, UserRole
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.auth_service import AuthService

_TestSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

LOGIN_PATH = "/api/v1/auth/login"
REGISTER_PATH = "/api/v1/auth/register"
REFRESH_PATH = "/api/v1/auth/refresh"
LOGOUT_PATH = "/api/v1/auth/logout"
USERS_ME_PATH = "/api/v1/users/me"

STRONG_PASSWORD = "CircuitTest!2026"
WEAK_PASSWORD = "onlylowercase"


def _count(session: Session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def _register(
    client: TestClient,
    *,
    email: str | None = None,
    password: str = STRONG_PASSWORD,
    full_name: str = "Founder One",
    organisation_name: str = "Hardening Org",
    extra: dict[str, Any] | None = None,
):
    payload: dict[str, Any] = {
        "email": email or f"founder{uuid4().hex[:8]}@example.com",
        "password": password,
        "full_name": full_name,
        "organisation_name": organisation_name,
    }
    if extra:
        payload.update(extra)
    return client.post(REGISTER_PATH, json=payload)


def _login(client: TestClient, email: str, password: str = STRONG_PASSWORD):
    return client.post(LOGIN_PATH, json={"email": email, "password": password})


def _raw_refresh_token(response) -> str | None:
    return response.cookies.get(REFRESH_COOKIE_NAME)


def _assert_cookie_set(response) -> None:
    set_cookie = response.headers.get("set-cookie", "").lower()
    assert f"{REFRESH_COOKIE_NAME}=" in set_cookie, set_cookie
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "path=" in set_cookie


def _assert_cookie_cleared(response) -> None:
    set_cookie = response.headers.get("set-cookie", "").lower()
    assert "max-age=0" in set_cookie


def _refresh(client: TestClient, cookie_value: str | None = None):
    headers = {}
    if cookie_value is not None:
        headers["Cookie"] = f"{REFRESH_COOKIE_NAME}={cookie_value}"
    return client.post(REFRESH_PATH, headers=headers)


# --------------------------------------------------------------------------- registration


def test_valid_registration_creates_org_and_admin_atomically(
    client: TestClient, db_session: Session
) -> None:
    response = _register(
        client,
        email="Founder@Example.COM",
        organisation_name="Northwind Circular",
        full_name="  Ada Lovelace  ",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == "founder@example.com"
    assert body["full_name"] == "Ada Lovelace"
    assert body["role"] == UserRole.ADMIN.value
    assert body["is_active"] is True
    assert "password" not in body
    assert "password_hash" not in body

    user = db_session.scalar(select(User).where(User.email == "founder@example.com"))
    assert user is not None
    assert user.role is UserRole.ADMIN
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(STRONG_PASSWORD, user.password_hash)
    assert not verify_password(STRONG_PASSWORD + "x", user.password_hash)

    organisation = db_session.get(Organisation, user.organisation_id)
    assert organisation is not None
    assert organisation.name == "Northwind Circular"
    assert organisation.slug == "northwind-circular"

    audit = db_session.scalar(
        select(AuditEvent).where(AuditEvent.action == "auth.registered")
    )
    assert audit is not None
    assert audit.entity_id == user.id


def test_registration_missing_email(client: TestClient) -> None:
    # Omit the required email field entirely (sending null is coerced, so omission
    # is the correct way to test a missing required field).
    payload = {
        "password": STRONG_PASSWORD,
        "full_name": "No Email",
        "organisation_name": "No Email Works",
    }
    response = client.post(REGISTER_PATH, json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_registration_invalid_email(client: TestClient) -> None:
    response = _register(client, email="not-an-email")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_registration_duplicate_email_is_atomic(
    client: TestClient, db_session: Session
) -> None:
    first = _register(client, email="dup@example.com")
    assert first.status_code == 201
    org_count_before = _count(db_session, Organisation)

    response = _register(
        client,
        email="DUP@example.com",
        organisation_name="Another Works",
        full_name="Another Founder",
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_already_registered"

    org_count_after = _count(db_session, Organisation)
    assert org_count_after == org_count_before
    users = db_session.scalars(
        select(User).where(User.email == "dup@example.com")
    ).all()
    assert len(users) == 1


def test_registration_missing_password(client: TestClient) -> None:
    payload = {
        "email": f"nopw{uuid4().hex[:8]}@example.com",
        "full_name": "No Password",
        "organisation_name": "No Password Works",
    }
    response = client.post(REGISTER_PATH, json=payload)
    assert response.status_code == 422


def test_registration_weak_password_rejected(client: TestClient) -> None:
    response = _register(client, password=WEAK_PASSWORD)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_registration_malformed_json(client: TestClient) -> None:
    response = client.post(
        REGISTER_PATH,
        content=b"{not json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_registration_rejects_additional_unexpected_fields(client: TestClient) -> None:
    response = _register(
        client,
        extra={"role": "ADMIN", "is_admin": True, "organisation_id": str(uuid4())},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_concurrent_duplicate_registrations_create_one_account(
    client: TestClient, db_session: Session
) -> None:
    # Service-layer concurrency test with one session per thread (SQLAlchemy Session is
    # not thread-safe, so the shared TestClient/db_session cannot be used across threads).
    # The DB unique constraint on email plus IntegrityError handling in AuthService.register
    # guarantees exactly one account is created.
    email = f"concurrent{uuid4().hex[:8]}@example.com"
    successes: list[Any] = []
    conflicts: list[Any] = []

    def _call() -> None:
        session = _TestSession()
        try:
            service = AuthService(session)
            registered = service.register(
                RegisterRequest(
                    email=email,
                    password=STRONG_PASSWORD,
                    full_name="Concurrent Founder",
                    organisation_name="Concurrent Works",
                )
            )
            session.commit()
            successes.append(registered.organisation_id)
        except ConflictError:
            session.rollback()
            conflicts.append(True)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(_call) for _ in range(8)]
        for future in as_completed(futures):
            future.result()

    assert len(successes) == 1, f"expected exactly one success, got {len(successes)}"
    assert len(conflicts) == 7, f"expected seven conflicts, got {len(conflicts)}"

    from app.db.tenant import set_tenant_context

    # The winning registration committed on its own connection; bind the test
    # session to that tenant so RLS exposes the created rows for verification.
    set_tenant_context(db_session, successes[0])
    users = db_session.scalars(select(User).where(User.email == email)).all()
    assert len(users) == 1
    orgs = db_session.scalars(
        select(Organisation).where(Organisation.name == "Concurrent Works")
    ).all()
    assert len(orgs) == 1


def test_registration_first_user_receives_admin_role(
    client: TestClient, db_session: Session
) -> None:
    _register(client, email="first@example.com", organisation_name="First Org")
    user = db_session.scalar(select(User).where(User.email == "first@example.com"))
    assert user is not None
    assert user.role is UserRole.ADMIN


def test_failed_registration_leaves_no_partial_records(
    client: TestClient, db_session: Session
) -> None:
    orgs_before = _count(db_session, Organisation)
    users_before = _count(db_session, User)

    _register(client, email="bad-email")
    _register(client, email="weak2@example.com", password=WEAK_PASSWORD)
    first = _register(client, email="partial@example.com")
    assert first.status_code == 201
    _register(client, email="PARTIAL@example.com")

    assert _count(db_session, Organisation) == orgs_before + 1
    assert _count(db_session, User) == users_before + 1


# --------------------------------------------------------------------------- login


def test_login_valid_credentials(client: TestClient, db_session: Session) -> None:
    _register(client, email="login@example.com")
    response = _login(client, "login@example.com")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["access_token"]
    assert body["expires_in"] == 15 * 60
    assert body["user"]["email"] == "login@example.com"
    assert "password" not in body
    assert "password_hash" not in body
    _assert_cookie_set(response)


def test_login_incorrect_password(client: TestClient) -> None:
    _register(client, email="known@example.com")
    wrong = _login(client, "known@example.com", "WrongPassword!2026")
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "invalid_credentials"
    assert "set-cookie" not in wrong.headers


def test_login_unknown_account(client: TestClient) -> None:
    unknown = _login(client, "does-not-exist@example.com")
    assert unknown.status_code == 401
    assert unknown.json()["error"]["code"] == "invalid_credentials"


def test_login_disabled_account(client: TestClient, db_session: Session) -> None:
    _register(client, email="disabled@example.com")
    user = db_session.scalar(select(User).where(User.email == "disabled@example.com"))
    assert user is not None
    user.is_active = False
    db_session.commit()
    response = _login(client, "disabled@example.com")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_login_malformed_input(client: TestClient) -> None:
    response = client.post(
        LOGIN_PATH, content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422


def test_login_no_plaintext_stored(client: TestClient, db_session: Session) -> None:
    _register(client, email="nopw@example.com")
    _login(client, "nopw@example.com")
    user = db_session.scalar(select(User).where(User.email == "nopw@example.com"))
    assert user.password_hash != STRONG_PASSWORD
    assert not user.password_hash.startswith(STRONG_PASSWORD)
    assert user.password_hash.startswith("$argon2id$")


def test_login_returns_no_sensitive_data(client: TestClient) -> None:
    _register(client, email="nosens@example.com")
    body = _login(client, "nosens@example.com").json()
    for key in ("password", "password_hash", "refresh_token", "token_hash"):
        assert key not in body


def test_access_token_claims(client: TestClient, db_session: Session) -> None:
    _register(client, email="claims@example.com")
    response = _login(client, "claims@example.com")
    token = response.json()["access_token"]
    settings = get_settings()
    claims = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        audience="circuit-api",
        issuer="circuit",
    )
    assert claims["type"] == "access"
    assert claims["iss"] == "circuit"
    assert claims["aud"] == "circuit-api"
    assert "jti" in claims and "exp" in claims and "iat" in claims
    assert claims["role"] == UserRole.ADMIN.value
    assert "org" in claims


def test_refresh_cookie_configuration(client: TestClient, db_session: Session) -> None:
    _register(client, email="cookie@example.com")
    response = _login(client, "cookie@example.com")
    assert response.status_code == 200
    _assert_cookie_set(response)
    raw = _raw_refresh_token(response)
    assert raw
    row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    assert row is not None
    assert row.token_hash == hash_refresh_token(raw)
    assert row.token_hash != raw


# --------------------------------------------------------------------------- refresh token


def test_refresh_valid_token_rotates(client: TestClient, db_session: Session) -> None:
    _register(client, email="refresh@example.com")
    login_resp = _login(client, "refresh@example.com")
    old_token = _raw_refresh_token(login_resp)
    assert old_token

    resp = _refresh(client, old_token)
    assert resp.status_code == 200, resp.text
    new_token = _raw_refresh_token(resp)
    assert new_token
    assert new_token != old_token

    old_row = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(old_token)
        )
    )
    new_row = db_session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(new_token)
        )
    )
    assert old_row is not None and new_row is not None
    assert old_row.id != new_row.id
    assert old_row.family_id == new_row.family_id
    assert old_row.revoked_at is not None
    assert old_row.replaced_by_id == new_row.id
    assert new_row.revoked_at is None


def test_refresh_expired_token(client: TestClient, db_session: Session) -> None:
    _register(client, email="expire@example.com")
    login_resp = _login(client, "expire@example.com")
    raw = _raw_refresh_token(login_resp)
    row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    row.expires_at = datetime.now(UTC) - timedelta(days=1)
    db_session.commit()

    resp = _refresh(client, raw)
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "refresh_token_expired"


def test_refresh_invalid_token(client: TestClient) -> None:
    resp = _refresh(client, "not-a-real-refresh-token")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "invalid_refresh_token"

    resp = _refresh(client, None)
    assert resp.status_code == 401


def test_refresh_rotated_token_reuse_revokes_family(
    client: TestClient, db_session: Session
) -> None:
    _register(client, email="reuse@example.com")
    login_resp = _login(client, "reuse@example.com")
    old_token = _raw_refresh_token(login_resp)

    _refresh(client, old_token)
    resp = _refresh(client, old_token)
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "refresh_token_reused"

    family_id = db_session.scalar(
        select(RefreshToken.family_id).where(
            RefreshToken.token_hash == hash_refresh_token(old_token)
        )
    )
    db_session.expire_all()
    new_row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.family_id == family_id)
    )
    assert new_row is not None and new_row.revoked_at is not None
    audit = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.action == "auth.refresh_token_reuse_detected"
        )
    )
    assert audit is not None


def test_refresh_cookie_cleared_on_logout(
    client: TestClient, db_session: Session
) -> None:
    _register(client, email="logoutrefresh@example.com")
    login_resp = _login(client, "logoutrefresh@example.com")
    raw = _raw_refresh_token(login_resp)

    logout_resp = client.post(LOGOUT_PATH)
    assert logout_resp.status_code == 204
    _assert_cookie_cleared(logout_resp)

    resp = _refresh(client, raw)
    assert resp.status_code == 401


def test_refresh_token_stored_as_hash_not_plaintext(
    client: TestClient, db_session: Session
) -> None:
    _register(client, email="hash@example.com")
    login_resp = _login(client, "hash@example.com")
    raw = _raw_refresh_token(login_resp)
    assert raw
    row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    assert row is not None
    assert row.token_hash == hash_refresh_token(raw)
    assert row.token_hash != raw
    assert len(row.token_hash) == 64


def test_concurrent_refresh_attempts() -> None:
    # Service-layer concurrency test: one session per thread. All threads present the same
    # refresh token; exactly one rotation should succeed and the rest should fail because the
    # token is single-use (rotated/revoked on first successful use).
    # Register + login through the service layer with a committed session so the refresh token
    # is visible to the separate per-thread sessions.
    email = f"concrefresh{uuid4().hex[:8]}@example.com"
    setup = _TestSession()
    try:
        service = AuthService(setup)
        service.register(
            RegisterRequest(
                email=email,
                password=STRONG_PASSWORD,
                full_name="Concurrent Refresh",
                organisation_name="Concurrent Refresh Works",
            )
        )
        login_result = service.login(
            LoginRequest(email=email, password=STRONG_PASSWORD)
        )
        setup.commit()
        raw = login_result.refresh_token
    finally:
        setup.close()
    assert raw

    successes: list[Any] = []
    failures: list[Any] = []

    def _call() -> None:
        session = _TestSession()
        try:
            service = AuthService(session)
            try:
                service.refresh(raw)
                session.commit()
                successes.append(True)
            except UnauthorizedError:
                session.rollback()
                failures.append(True)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_call) for _ in range(6)]
        for future in as_completed(futures):
            future.result()

    assert len(successes) == 1, (
        f"expected exactly one success, got {len(successes)} successes and {len(failures)} failures"
    )
    assert len(failures) == 5


# --------------------------------------------------------------------------- logout


def test_logout_successful_and_repeated(
    client: TestClient, db_session: Session
) -> None:
    _register(client, email="logoutme@example.com")
    login_resp = _login(client, "logoutme@example.com")
    raw = _raw_refresh_token(login_resp)

    resp = client.post(LOGOUT_PATH)
    assert resp.status_code == 204
    _assert_cookie_cleared(resp)

    row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    assert row is not None and row.revoked_at is not None

    resp2 = client.post(LOGOUT_PATH)
    assert resp2.status_code == 204


def test_logout_invalid_cookie(client: TestClient) -> None:
    resp = client.post(
        LOGOUT_PATH, headers={"Cookie": f"{REFRESH_COOKIE_NAME}=garbage"}
    )
    assert resp.status_code == 204


def test_access_protected_after_logout(
    client: TestClient,
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    _register(client, email="afterlogout@example.com")
    login_resp = _login(client, "afterlogout@example.com")
    access_token = login_resp.json()["access_token"]
    _raw_refresh_token(login_resp)

    client.post(LOGOUT_PATH)

    resp = client.get(USERS_ME_PATH, headers=auth_headers(access_token))
    assert resp.status_code == 200


# --------------------------------------------------------------------------- authentication architecture


def test_cors_preflight_and_allowed_origin(client: TestClient) -> None:
    origin = "http://localhost:5173"
    resp = client.options(
        "/api/v1/auth/register",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert resp.status_code == 200
    assert origin in (resp.headers.get("access-control-allow-origin") or "")


def test_error_responses_do_not_leak_credentials_or_tokens(client: TestClient) -> None:
    secret = "SuperSecretPassword!999"
    resp = _register(client, email="leak@example.com", password=secret)
    assert resp.status_code == 201
    assert secret not in resp.text

    login_resp = _login(client, "leak@example.com", password=secret)
    assert secret not in login_resp.text
    assert "password_hash" not in login_resp.text
    assert "refresh_token" not in login_resp.text

    bad = _login(client, "leak@example.com", "wrong")
    assert secret not in bad.text


def test_jwt_signing_and_expiry_use_environment_config(client: TestClient) -> None:
    settings = get_settings()
    assert settings.jwt_secret_key != "CHANGE_ME"
    assert len(settings.jwt_secret_key) >= 32
    assert settings.jwt_algorithm == "HS256"
    assert settings.access_token_expire_minutes == 15


def test_refresh_cookie_is_httponly_and_samesite(client: TestClient) -> None:
    _register(client, email="httponly@example.com")
    response = _login(client, "httponly@example.com")
    _assert_cookie_set(response)


def test_no_password_in_error_details(client: TestClient) -> None:
    secret = "NoEchoPassword!123"
    resp = _register(client, email="noecho@example.com", password=secret)
    assert resp.status_code == 201
    body = resp.json()
    details = str(body.get("error", {}).get("details", []))
    assert secret not in details
