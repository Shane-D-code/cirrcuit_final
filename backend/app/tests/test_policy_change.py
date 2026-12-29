"""Tests for Milestone 8D: Regulatory Change Intelligence.

Covers change event creation, listing, review workflow, impact classification,
reassessment triggers, and tenant isolation.
"""

from __future__ import annotations

from app.models.user import UserRole


def _change_event_payload(seq: int) -> dict:
    return {
        "change_type": "amendment",
        "title": f"Test Change {seq}",
        "description": "A test regulatory change.",
        "impact_classification": "REQUIRES_REVIEW",
        "reassessment_required": False,
        "ai_suggested": False,
    }


# ---------------------------------------------------------------------------
# Change event CRUD
# ---------------------------------------------------------------------------


def test_create_and_list_change_events(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(1),
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["title"] == "Test Change 1"
    assert data["change_type"] == "amendment"
    assert data["review_status"] == "pending"
    assert data["ai_suggested"] is False

    resp = client.get("/api/v1/policy/change-intelligence/", headers=headers)
    assert resp.status_code == 200, resp.text
    events = resp.json()
    assert any(e["title"] == "Test Change 1" for e in events)


def test_create_change_event_rejects_operator(
    client, material_workspace, set_user_role
):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.OPERATOR)

    resp = client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(2),
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


# ---------------------------------------------------------------------------
# Review workflow
# ---------------------------------------------------------------------------


def test_review_change_event(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    create = client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(3),
        headers=headers,
    )
    event_id = create.json()["id"]

    resp = client.post(
        f"/api/v1/policy/change-intelligence/{event_id}/review",
        json={"decision": "approved", "decision_reason": "Verified amendment"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["review_status"] == "approved"
    assert resp.json()["reviewer_decision"] == "approved"


def test_review_change_event_rejects_operator(
    client, material_workspace, set_user_role
):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    create = client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(4),
        headers=headers,
    )
    event_id = create.json()["id"]

    set_user_role(workspace["user_id"], UserRole.OPERATOR)

    resp = client.post(
        f"/api/v1/policy/change-intelligence/{event_id}/review",
        json={"decision": "approved"},
        headers=headers,
    )
    assert resp.status_code == 403, resp.text


# ---------------------------------------------------------------------------
# Impact classification
# ---------------------------------------------------------------------------


def test_classify_impact(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.post(
        "/api/v1/policy/change-intelligence/classify-impact",
        json={
            "change_type": "amendment",
            "affected_obligation_count": 2,
            "affected_rule_count": 1,
            "affected_profile_count": 0,
            "affected_organisation_count": 1,
            "ai_suggested": False,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["classification"] == "CONFIRMED_IMPACT"


def test_classify_impact_ai_suggested(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    resp = client.post(
        "/api/v1/policy/change-intelligence/classify-impact",
        json={
            "change_type": "changed_clause",
            "affected_obligation_count": 1,
            "affected_rule_count": 0,
            "affected_profile_count": 0,
            "affected_organisation_count": 0,
            "ai_suggested": True,
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["classification"] == "POTENTIAL_IMPACT"


# ---------------------------------------------------------------------------
# Reassessment trigger
# ---------------------------------------------------------------------------


def test_should_reassess(client, material_workspace, set_user_role):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    create = client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(5),
        headers=headers,
    )
    event_id = create.json()["id"]

    resp = client.post(
        f"/api/v1/policy/change-intelligence/{event_id}/should-reassess",
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "should_reassess" in data
    assert "triggers" in data


# ---------------------------------------------------------------------------
# Tenant isolation
# ---------------------------------------------------------------------------


def test_cross_tenant_change_event_isolation(client, material_workspace, set_user_role):
    workspace_a = material_workspace(role=None)
    headers_a = workspace_a["headers"]
    set_user_role(workspace_a["user_id"], UserRole.ANALYST)

    client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(10),
        headers=headers_a,
    )

    workspace_b = material_workspace(role=None)
    headers_b = workspace_b["headers"]
    set_user_role(workspace_b["user_id"], UserRole.ANALYST)

    resp = client.get("/api/v1/policy/change-intelligence/", headers=headers_b)
    assert resp.status_code == 200, resp.text
    events = resp.json()
    assert not any(e["title"] == "Test Change 10" for e in events)


def test_cross_tenant_change_event_get_returns_404(
    client, material_workspace, set_user_role
):
    workspace = material_workspace(role=None)
    headers = workspace["headers"]
    set_user_role(workspace["user_id"], UserRole.ANALYST)

    create = client.post(
        "/api/v1/policy/change-intelligence/",
        json=_change_event_payload(11),
        headers=headers,
    )
    event_id = create.json()["id"]

    workspace2 = material_workspace(role=None)
    headers2 = workspace2["headers"]
    set_user_role(workspace2["user_id"], UserRole.ANALYST)

    resp = client.get(
        f"/api/v1/policy/change-intelligence/{event_id}", headers=headers2
    )
    assert resp.status_code == 404, resp.text
