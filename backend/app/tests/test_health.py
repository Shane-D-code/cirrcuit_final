from fastapi.testclient import TestClient

from app.core.config import get_settings


def test_application_starts_and_liveness_returns_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "CIRCUIT"
    assert body["version"] == "0.1.0"
    assert body["environment"] == "test"
    assert body["timestamp"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"]


def test_liveness_honours_safe_request_id_header(client: TestClient) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "trace-test-123"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "trace-test-123"


def test_readiness_verifies_database_and_postgis(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["postgis"] == "enabled"
    assert body["checks"]["postgis_version"]


def test_docs_redoc_and_openapi_are_available(client: TestClient) -> None:
    docs = client.get("/docs")
    redoc = client.get("/redoc")
    openapi = client.get("/api/v1/openapi.json")

    assert docs.status_code == 200
    assert "text/html" in docs.headers["content-type"]
    assert redoc.status_code == 200
    assert "text/html" in redoc.headers["content-type"]
    assert openapi.status_code == 200

    schema = openapi.json()
    assert schema["info"]["title"] == "CIRCUIT API"
    paths = schema["paths"]
    for expected_path in (
        "/api/v1/health",
        "/api/v1/health/ready",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/users/me",
        "/api/v1/organisations",
        "/api/v1/organisations/me",
        "/api/v1/audit-events",
    ):
        assert expected_path in paths


def test_unknown_route_returns_consistent_error_envelope(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"]
    assert body["error"]["request_id"] == response.headers["x-request-id"]
    assert "Traceback" not in response.text


def test_cors_allows_configured_frontend_origin_only(client: TestClient) -> None:
    allowed_origin = get_settings().cors_origin_list[0]
    allowed = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,authorization",
        },
    )
    denied = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == allowed_origin
    assert allowed.headers["access-control-allow-credentials"] == "true"
    assert "access-control-allow-origin" not in denied.headers
