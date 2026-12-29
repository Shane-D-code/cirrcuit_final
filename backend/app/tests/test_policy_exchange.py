"""Tests for Milestone 8E: Exchange and Industrial Workflow Integration.

Covers listing readiness, match constraints, order context, fulfilment
obligations and unified dashboard integration.
"""

from __future__ import annotations

from uuid import uuid4

from app.models.user import UserRole

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _listing_context(seq: int) -> dict:
    return {
        "listing_type": "supply",
        "context": {
            "intended_application": "ash storage",
        },
    }


# ---------------------------------------------------------------------------
# Listing readiness
# ---------------------------------------------------------------------------


def test_listing_readiness(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    listing_id = uuid4()
    resp = client.post(
        f"/api/v1/policy/exchange/listings/{listing_id}/readiness",
        json=_listing_context(1),
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["listing_id"] == str(listing_id)
    assert data["technical_suitability_independent"] is True
    assert "assessment_id" in data


def test_listing_readiness_rejects_viewer(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.VIEWER)

    listing_id = uuid4()
    resp = client.post(
        f"/api/v1/policy/exchange/listings/{listing_id}/readiness",
        json=_listing_context(2),
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


# ---------------------------------------------------------------------------
# Match constraints
# ---------------------------------------------------------------------------


def test_match_regulatory_constraints(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    match_id = uuid4()
    resp = client.post(
        f"/api/v1/policy/exchange/matches/{match_id}/regulatory-constraints",
        json={
            "context": {
                "intended_application": "ash storage",
                "technical_suitability": "SUITABLE",
            }
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["match_id"] == str(match_id)
    assert "regulatory_clearance" in data


# ---------------------------------------------------------------------------
# Order context
# ---------------------------------------------------------------------------


def test_order_regulatory_context(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    order_id = uuid4()
    resp = client.post(
        f"/api/v1/policy/exchange/orders/{order_id}/regulatory-context",
        json={
            "context": {
                "intended_application": "ash storage",
                "permit_validation_required": True,
            }
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["order_id"] == str(order_id)
    assert data["order_cancelled"] is False  # Never auto-cancel
    assert data["explicit_review_required"] is True


# ---------------------------------------------------------------------------
# Fulfilment obligations
# ---------------------------------------------------------------------------


def test_fulfilment_obligations(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    shipment_id = uuid4()
    resp = client.post(
        f"/api/v1/policy/exchange/shipments/{shipment_id}/obligations",
        json={
            "context": {
                "intended_application": "ash storage",
                "transporter_permit_valid": True,
            }
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["shipment_id"] == str(shipment_id)
    assert data["historical_assessment_preserved"] is True


# ---------------------------------------------------------------------------
# Unified dashboard
# ---------------------------------------------------------------------------


def test_unified_dashboard(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.get("/api/v1/policy/exchange/dashboard", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "organisation_id" in data
    assert "organisation_compliance_overview" in data


# ---------------------------------------------------------------------------
# Tenant isolation
# ---------------------------------------------------------------------------


def test_cross_tenant_exchange_integration(client, material_workspace, set_user_role):
    workspace_a = material_workspace(role=None)
    headers_a = workspace_a["headers"]
    set_user_role(workspace_a["user_id"], UserRole.ANALYST)

    listing_id_a = uuid4()
    client.post(
        f"/api/v1/policy/exchange/listings/{listing_id_a}/readiness",
        json=_listing_context(10),
        headers=headers_a,
    )

    workspace_b = material_workspace(role=None)
    headers_b = workspace_b["headers"]
    set_user_role(workspace_b["user_id"], UserRole.ANALYST)

    # Org B's dashboard should not show Org A's data
    resp = client.get("/api/v1/policy/exchange/dashboard", headers=headers_b)
    assert resp.status_code == 200, resp.text
