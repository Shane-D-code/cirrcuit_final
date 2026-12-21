from collections.abc import Callable
from typing import Any
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.organisation import Organisation
from app.tests.conftest import TEST_PASSWORD


def _login_payload(email: str) -> dict[str, str]:
    return {"email": email, "password": TEST_PASSWORD}


def _create_org_account(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
) -> tuple[dict[str, Any], str]:
    account = register_organisation()
    email = account["payload"]["email"]
    login_response = client.post("/api/v1/auth/login", json=_login_payload(email))
    assert login_response.status_code == 200
    return account, login_response.json()["access_token"]


def test_get_and_update_my_organisation(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
    db_session: Session,
) -> None:
    account = register_organisation(
        email="org@example.com",
        organisation_name="Foundry Symbiosis",
    )
    session_body = login("org@example.com")
    headers = auth_headers(session_body["access_token"])
    organisation_id = account["user"]["organisation_id"]

    before = client.get("/api/v1/organisations/me", headers=headers)
    update = client.patch(
        "/api/v1/organisations/me",
        headers=headers,
        json={
            "name": "Foundry Symbiosis Ltd",
            "description": "Industrial by-product exchange in the Humber cluster.",
            "industry_type": "Manufacturing",
            "country": "GB",
        },
    )
    after = client.get("/api/v1/organisations/me", headers=headers)
    by_id = client.get(f"/api/v1/organisations/{organisation_id}", headers=headers)

    assert before.status_code == 200
    assert before.json()["slug"] == "foundry-symbiosis"
    assert before.json()["description"] is None
    assert update.status_code == 200
    body = update.json()
    assert body["name"] == "Foundry Symbiosis Ltd"
    assert body["description"].startswith("Industrial by-product")
    assert body["industry_type"] == "Manufacturing"
    assert body["country"] == "GB"
    assert after.json()["name"] == "Foundry Symbiosis Ltd"
    assert by_id.status_code == 200
    assert by_id.json()["id"] == organisation_id

    db_session.expire_all()
    organisation = db_session.get(Organisation, UUID(organisation_id))
    assert organisation is not None
    assert organisation.industry_type == "Manufacturing"


def test_organisation_update_validation_and_authentication(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    register_organisation(email="org-validation@example.com")
    session_body = login("org-validation@example.com")
    headers = auth_headers(session_body["access_token"])

    null_name = client.patch(
        "/api/v1/organisations/me",
        headers=headers,
        json={"name": None},
    )
    invalid_extra = client.patch(
        "/api/v1/organisations/me",
        headers=headers,
        json={"slug": "changed-slug"},
    )
    unauthenticated = client.get("/api/v1/organisations/me")

    assert null_name.status_code == 422
    assert invalid_extra.status_code == 422
    assert unauthenticated.status_code == 401
    assert unauthenticated.json()["error"]["code"] == "authentication_required"


def test_admin_can_create_organisations_with_unique_slugs_without_changing_own_org(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    account = register_organisation(
        email="creator@example.com",
        organisation_name="Primary Organisation",
    )
    session_body = login("creator@example.com")
    headers = auth_headers(session_body["access_token"])

    created = client.post(
        "/api/v1/organisations",
        headers=headers,
        json={
            "name": "Secondary Industries",
            "slug": "secondary-industries",
            "description": "A separately registered organisation.",
            "industry_type": "Energy",
            "country": "DE",
        },
    )
    duplicate = client.post(
        "/api/v1/organisations",
        headers=headers,
        json={"name": "Secondary Again", "slug": "secondary-industries"},
    )
    auto_slug = client.post(
        "/api/v1/organisations",
        headers=headers,
        json={"name": "Automatic Slug Works"},
    )
    own = client.get("/api/v1/organisations/me", headers=headers)

    assert created.status_code == 201
    assert created.json()["slug"] == "secondary-industries"
    assert created.json()["id"] != account["user"]["organisation_id"]
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "organisation_slug_taken"
    assert auto_slug.status_code == 201
    assert auto_slug.json()["slug"] == "automatic-slug-works"
    assert own.status_code == 200
    assert own.json()["id"] == account["user"]["organisation_id"]


def test_organisation_isolation_blocks_cross_tenant_access_and_audit_leakage(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    account_a = register_organisation(
        email="tenant-a@example.com",
        organisation_name="Tenant Alpha",
    )
    login_a = client.post(
        "/api/v1/auth/login", json=_login_payload("tenant-a@example.com")
    )
    assert login_a.status_code == 200
    token_a = login_a.json()["access_token"]
    headers_a = auth_headers(token_a)
    org_a_id = account_a["user"]["organisation_id"]

    client.cookies.clear()
    account_b = register_organisation(
        email="tenant-b@example.com",
        organisation_name="Tenant Beta",
    )
    login_b = client.post(
        "/api/v1/auth/login", json=_login_payload("tenant-b@example.com")
    )
    assert login_b.status_code == 200
    token_b = login_b.json()["access_token"]
    headers_b = auth_headers(token_b)
    org_b_id = account_b["user"]["organisation_id"]

    cross_tenant = client.get(f"/api/v1/organisations/{org_b_id}", headers=headers_a)
    own_tenant = client.get(f"/api/v1/organisations/{org_a_id}", headers=headers_a)
    reverse_cross_tenant = client.get(
        f"/api/v1/organisations/{org_a_id}", headers=headers_b
    )

    assert cross_tenant.status_code == 404
    assert cross_tenant.json()["error"]["code"] == "organisation_not_found"
    assert "Tenant Beta" not in cross_tenant.text
    assert own_tenant.status_code == 200
    assert own_tenant.json()["id"] == org_a_id
    assert reverse_cross_tenant.status_code == 404

    # Updating tenant A must never touch tenant B.
    update_a = client.patch(
        "/api/v1/organisations/me",
        headers=headers_a,
        json={"description": "Alpha-only description"},
    )
    tenant_b_view = client.get("/api/v1/organisations/me", headers=headers_b)
    assert update_a.status_code == 200
    assert tenant_b_view.status_code == 200
    assert tenant_b_view.json()["description"] is None
    assert tenant_b_view.json()["id"] == org_b_id

    events_a = client.get("/api/v1/audit-events?limit=50", headers=headers_a)
    events_b = client.get("/api/v1/audit-events?limit=50", headers=headers_b)
    assert events_a.status_code == 200
    assert events_b.status_code == 200
    events_a_body = events_a.json()
    events_b_body = events_b.json()
    assert events_a_body
    assert events_b_body
    assert {event["organisation_id"] for event in events_a_body} == {org_a_id}
    assert {event["organisation_id"] for event in events_b_body} == {org_b_id}
    assert all(
        event["actor_user_id"] != account_b["user"]["id"] for event in events_a_body
    )
    assert any(event["action"] == "organisation.updated" for event in events_a_body)
    assert all(event["action"] != "organisation.updated" for event in events_b_body)


def test_audit_events_require_auth_and_validate_limit(
    client: TestClient,
    register_organisation: Callable[..., dict[str, Any]],
    login: Callable[..., dict[str, Any]],
    auth_headers: Callable[[str], dict[str, str]],
) -> None:
    register_organisation(email="audit@example.com")
    session_body = login("audit@example.com")
    headers = auth_headers(session_body["access_token"])

    unauthenticated = client.get("/api/v1/audit-events")
    invalid_limit = client.get("/api/v1/audit-events?limit=0", headers=headers)
    valid = client.get("/api/v1/audit-events?limit=1", headers=headers)

    assert unauthenticated.status_code == 401
    assert invalid_limit.status_code == 422
    assert invalid_limit.json()["error"]["code"] == "validation_error"
    assert valid.status_code == 200
    assert len(valid.json()) == 1
    assert "metadata" in valid.json()[0]
