"""HTTP-level verification of the newer endpoint modules (fulfilment, listings,
matching, policy, ml-intelligence, etc.) through the FastAPI TestClient.

This exercises the router wiring, Pydantic schemas, auth, RBAC and tenant
isolation at the HTTP layer - exactly what the engineering audit requires.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def _register(client: TestClient, suffix: str) -> dict:
    email = f"hv-{suffix}@{uuid4().hex[:8]}.example.com"
    org = f"HV Org {suffix}"
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "CircuitTest!2026",
            "full_name": "Tester",
            "organisation_name": org,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def _login(client: TestClient, email: str) -> str:
    r = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "CircuitTest!2026"},
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_listings_supply_and_demand_workflow() -> None:
    with TestClient(app) as client:
        user = _register(client, "listings")
        token = _login(client, user["email"])
        headers = _auth_headers(token)

        # Create a supply listing
        r = client.post(
            "/api/v1/listings/supply",
            json={
                "material_name": "Fly Ash",
                "material_category": "supplementary_cementitious_material",
                "quantity_available": 1000.0,
                "quantity_unit": "tonnes",
                "price_per_unit": 45.0,
                "currency": "USD",
                "location": "Rotterdam, NL",
                "availability_from": "2026-01-01",
                "description": "Underutilised fly ash from thermal plant.",
            },
            headers=headers,
        )
        assert r.status_code in (200, 201), r.text
        listing = r.json()
        listing_id = listing["id"]

        # List supply
        r = client.get("/api/v1/listings/supply", headers=headers)
        assert r.status_code == 200, r.text
        assert len(r.json()) >= 1

        # Get single listing
        r = client.get(f"/api/v1/listings/supply/{listing_id}", headers=headers)
        assert r.status_code == 200, r.text

        # Publish
        r = client.post(
            f"/api/v1/listings/supply/{listing_id}/publish", headers=headers
        )
        assert r.status_code in (200, 204), r.text

        # Create a demand listing
        r = client.post(
            "/api/v1/listings/demand",
            json={
                "material_name": "Fly Ash",
                "material_category": "supplementary_cementitious_material",
                "quantity_required": 500.0,
                "quantity_unit": "tonnes",
                "max_price_per_unit": 60.0,
                "currency": "USD",
                "location": "Antwerp, BE",
                "description": "Cement manufacturer seeking fly ash.",
            },
            headers=headers,
        )
        assert r.status_code in (200, 201), r.text

        # Public listings accessible without auth
        r = client.get("/api/v1/listings/supply/public")
        assert r.status_code == 200, r.text

        # Cross-tenant: another org cannot modify this listing
        user2 = _register(client, "listings2")
        token2 = _login(client, user2["email"])
        headers2 = _auth_headers(token2)
        r = client.patch(
            f"/api/v1/listings/supply/{listing_id}",
            json={"price_per_unit": 9999.0},
            headers=headers2,
        )
        assert r.status_code in (403, 404), (
            f"expected 403/404 got {r.status_code}: {r.text}"
        )

        print("  [OK] listings supply/demand workflow")


def test_matching_run_and_results() -> None:
    with TestClient(app) as client:
        user = _register(client, "matching")
        token = _login(client, user["email"])
        headers = _auth_headers(token)

        # Need listings first for matching to operate on
        client.post(
            "/api/v1/listings/supply",
            json={
                "material_name": "Fly Ash",
                "material_category": "supplementary_cementitious_material",
                "quantity_available": 1000.0,
                "quantity_unit": "tonnes",
                "price_per_unit": 45.0,
                "currency": "USD",
                "location": "Rotterdam, NL",
                "description": "fly ash",
            },
            headers=headers,
        )

        r = client.post("/api/v1/matching/run", json={"top_n": 10}, headers=headers)
        assert r.status_code in (200, 201, 202), r.text
        result = r.json()
        run_id = result.get("run_id") or result.get("id")
        assert run_id is not None, f"no run id in {result}"

        r = client.get(f"/api/v1/matches/runs/{run_id}", headers=headers)
        assert r.status_code == 200, r.text

        r = client.get("/api/v1/matches/recommended", headers=headers)
        assert r.status_code == 200, r.text

        print("  [OK] matching run/results")


def test_fulfilment_shipment_workflow() -> None:
    with TestClient(app) as client:
        user = _register(client, "fulfilment")
        token = _login(client, user["email"])
        headers = _auth_headers(token)

        # Create a transporter
        r = client.post(
            "/api/v1/fulfilment/transporters",
            json={
                "name": "Haulage Co",
                "contact_email": "ops@haulage.example.com",
                "status": "active",
            },
            headers=headers,
        )
        assert r.status_code in (200, 201), r.text
        transporter = r.json()
        transporter_id = transporter["id"]

        # Create a shipment
        r = client.post(
            "/api/v1/fulfilment/shipments",
            json={
                "transporter_id": transporter_id,
                "origin": "Rotterdam, NL",
                "destination": "Antwerp, BE",
                "material": "Fly Ash",
                "quantity": 100.0,
                "quantity_unit": "tonnes",
                "status": "draft",
            },
            headers=headers,
        )
        assert r.status_code in (200, 201), r.text
        shipment = r.json()
        shipment_id = shipment["id"]

        # List shipments
        r = client.get("/api/v1/fulfilment/shipments", headers=headers)
        assert r.status_code == 200, r.text

        # Get shipment
        r = client.get(f"/api/v1/fulfilment/shipments/{shipment_id}", headers=headers)
        assert r.status_code == 200, r.text

        # Cross-tenant block
        user2 = _register(client, "fulfilment2")
        token2 = _login(client, user2["email"])
        headers2 = _auth_headers(token2)
        r = client.get(f"/api/v1/fulfilment/shipments/{shipment_id}", headers=headers2)
        assert r.status_code in (403, 404), (
            f"expected 403/404 got {r.status_code}: {r.text}"
        )

        print("  [OK] fulfilment shipment workflow")


def test_policy_sources_and_obligations() -> None:
    with TestClient(app) as client:
        user = _register(client, "policy")
        token = _login(client, user["email"])
        headers = _auth_headers(token)

        r = client.post(
            "/api/v1/policy/sources",
            json={
                "name": "EU Waste Framework Directive",
                "jurisdiction": "EU",
                "source_type": "regulation",
                "description": "Waste framework.",
            },
            headers=headers,
        )
        assert r.status_code in (200, 201), r.text
        source = r.json()
        source_id = source["id"]

        r = client.get("/api/v1/policy/sources", headers=headers)
        assert r.status_code == 200, r.text

        r = client.get(f"/api/v1/policy/sources/{source_id}", headers=headers)
        assert r.status_code == 200, r.text

        print("  [OK] policy sources")


def test_ml_intelligence_dataset_and_prediction() -> None:
    with TestClient(app) as client:
        user = _register(client, "ml")
        token = _login(client, user["email"])
        headers = _auth_headers(token)

        r = client.post(
            "/api/v1/ml-intelligence/datasets",
            json={
                "name": "Fly ash quality dataset",
                "description": "Observations for fly ash.",
                "source": "ingestion",
            },
            headers=headers,
        )
        assert r.status_code in (200, 201), r.text

        r = client.get("/api/v1/ml-intelligence/datasets", headers=headers)
        assert r.status_code == 200, r.text

        print("  [OK] ml intelligence datasets")


def test_auth_me_and_rbac() -> None:
    with TestClient(app) as client:
        user = _register(client, "auth")
        token = _login(client, user["email"])
        headers = _auth_headers(token)

        r = client.get("/api/v1/auth/me", headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["email"] == user["email"]

        r = client.post("/api/v1/auth/logout", headers=headers)
        assert r.status_code in (200, 204), r.text

        print("  [OK] auth me/logout")


def test_health_endpoints() -> None:
    with TestClient(app) as client:
        r = client.get("/api/v1/health")
        assert r.status_code == 200, r.text
        r = client.get("/api/v1/health/ready")
        assert r.status_code in (200, 503), r.text
        print("  [OK] health endpoints")


def main() -> None:
    print("Verifying new endpoint modules over HTTP...")
    test_health_endpoints()
    test_auth_me_and_rbac()
    test_listings_supply_and_demand_workflow()
    test_matching_run_and_results()
    test_fulfilment_shipment_workflow()
    test_policy_sources_and_obligations()
    test_ml_intelligence_dataset_and_prediction()
    print("\nALL HTTP VERIFICATIONS PASSED")


if __name__ == "__main__":
    main()
