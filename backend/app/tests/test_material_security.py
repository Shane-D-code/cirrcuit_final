"""Tests for material intelligence security and organisation isolation."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import UserRole


def _profile_payload(ws: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_concept_id": str(ws["concept"].id),
        "profile_type": "ORGANISATION",
        "profile_name": "Security Test Profile",
        "organisation_id": ws["organisation_id"],
    }
    payload.update(overrides)
    return payload


def _create_profile(
    client: TestClient,
    ws: dict[str, Any],
    *,
    profile_type: str = "ORGANISATION",
    name: str = "Security Test Profile",
) -> str:
    resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(
            ws,
            profile_type=profile_type,
            profile_name=name,
            organisation_id=(
                None if profile_type == "GLOBAL_REFERENCE" else ws["organisation_id"]
            ),
        ),
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _observation_payload(
    ws: dict[str, Any], profile_id: str, **overrides: Any
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_profile_id": profile_id,
        "material_concept_id": str(ws["concept"].id),
        "property_definition_id": str(ws["definition"].id),
        "property_name": "Density",
        "raw_value": "2.5 g/cm3",
        "numeric_value": 2.5,
        "canonical_unit": "g/cm3",
        "measurement_basis": "as-received",
        "observation_status": "VERIFIED",
    }
    payload.update(overrides)
    return payload


def _create_observation(
    client: TestClient,
    ws: dict[str, Any],
    profile_id: str,
    **overrides: Any,
) -> dict[str, Any]:
    resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=_observation_payload(ws, profile_id, **overrides),
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_unauthenticated_requests_are_rejected(
    client: TestClient,
) -> None:
    """Material intelligence endpoints require authentication."""
    profile_payload = {
        "material_concept_id": str(uuid4()),
        "profile_type": "ORGANISATION",
        "profile_name": "Unauthenticated",
    }

    create_resp = client.post(
        "/api/v1/material-intelligence/profiles", json=profile_payload
    )
    assert create_resp.status_code == 401

    list_resp = client.get("/api/v1/material-intelligence/profiles")
    assert list_resp.status_code == 401

    stats_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{uuid4()}/statistics"
    )
    assert stats_resp.status_code == 401

    obs_resp = client.get(f"/api/v1/material-intelligence/observations/{uuid4()}")
    assert obs_resp.status_code == 401


def test_cross_tenant_profile_access_denied(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Users cannot read, update, filter or list profiles of another organisation."""
    ws_a = material_workspace(email="cross_org_a@example.com")
    ws_b = material_workspace(email="cross_org_b@example.com")
    profile_id = _create_profile(client, ws_a, name="Org A Profile")

    get_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        headers=ws_b["headers"],
    )
    assert get_resp.status_code in (403, 404)

    patch_resp = client.patch(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        json={"profile_name": "Hijacked"},
        headers=ws_b["headers"],
    )
    assert patch_resp.status_code in (403, 404)

    list_resp = client.get(
        "/api/v1/material-intelligence/profiles", headers=ws_b["headers"]
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 0

    filter_resp = client.get(
        "/api/v1/material-intelligence/profiles",
        params={"organisation_id": ws_a["organisation_id"]},
        headers=ws_b["headers"],
    )
    assert filter_resp.status_code == 403


def test_global_reference_read_only_for_ordinary_users(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Global references are readable by all but writable only by admins."""
    admin_ws = material_workspace(email="sec_global_admin@example.com")
    viewer_ws = material_workspace(
        email="sec_global_viewer@example.com", role=UserRole.VIEWER
    )
    analyst_ws = material_workspace(
        email="sec_global_analyst@example.com", role=UserRole.ANALYST
    )
    profile_id = _create_profile(
        client,
        admin_ws,
        profile_type="GLOBAL_REFERENCE",
        name="Global Reference Material",
    )

    for ws in (viewer_ws, analyst_ws):
        read_resp = client.get(
            f"/api/v1/material-intelligence/profiles/{profile_id}",
            headers=ws["headers"],
        )
        assert read_resp.status_code == 200

        patch_resp = client.patch(
            f"/api/v1/material-intelligence/profiles/{profile_id}",
            json={"profile_name": "Unauthorised Update"},
            headers=ws["headers"],
        )
        assert patch_resp.status_code == 403

    admin_patch = client.patch(
        f"/api/v1/material-intelligence/profiles/{profile_id}",
        json={"profile_name": "Admin Approved Update"},
        headers=admin_ws["headers"],
    )
    assert admin_patch.status_code == 200, admin_patch.text
    assert admin_patch.json()["profile_name"] == "Admin Approved Update"


def test_global_reference_creation_requires_admin(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Only admins may create global reference profiles."""
    analyst_ws = material_workspace(
        email="sec_global_creator@example.com", role=UserRole.ANALYST
    )

    global_resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(
            analyst_ws,
            profile_type="GLOBAL_REFERENCE",
            profile_name="Analyst Global Ref",
            organisation_id=None,
        ),
        headers=analyst_ws["headers"],
    )
    assert global_resp.status_code == 403

    org_resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=_profile_payload(
            analyst_ws,
            profile_type="ORGANISATION",
            profile_name="Analyst Org Profile",
        ),
        headers=analyst_ws["headers"],
    )
    assert org_resp.status_code == 201, org_resp.text


def test_observation_organisation_isolation_and_compare(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Observations cannot be read, mutated or compared across tenants."""
    ws_a = material_workspace(email="sec_obs_a@example.com")
    ws_b = material_workspace(email="sec_obs_b@example.com")
    profile_a = _create_profile(client, ws_a, name="Org A Observations")
    obs_a1 = _create_observation(client, ws_a, profile_a)
    obs_a2 = _create_observation(
        client, ws_a, profile_a, raw_value="2.7 g/cm3", numeric_value=2.7
    )

    profile_b = _create_profile(client, ws_b, name="Org B Observations")
    obs_b = _create_observation(client, ws_b, profile_b)

    get_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs_a1['id']}",
        headers=ws_b["headers"],
    )
    assert get_resp.status_code in (403, 404)

    list_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_a}/observations",
        headers=ws_b["headers"],
    )
    assert list_resp.status_code in (403, 404)

    review_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs_a1['id']}/review",
        headers=ws_b["headers"],
    )
    assert review_resp.status_code in (403, 404)

    supersede_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs_a1['id']}/supersede",
        json={"correction_reason": "cross tenant"},
        headers=ws_b["headers"],
    )
    assert supersede_resp.status_code in (403, 404)

    versions_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs_a1['id']}/versions",
        headers=ws_b["headers"],
    )
    assert versions_resp.status_code in (403, 404)

    conditions_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs_a1['id']}/conditions",
        json={"temperature_celsius": 20.0},
        headers=ws_b["headers"],
    )
    assert conditions_resp.status_code in (403, 404)

    compare_a_a = client.post(
        "/api/v1/material-intelligence/observations/compare",
        json={"obs_a_id": obs_a1["id"], "obs_b_id": obs_a2["id"]},
        headers=ws_b["headers"],
    )
    assert compare_a_a.status_code in (403, 404)

    compare_b_a = client.post(
        "/api/v1/material-intelligence/observations/compare",
        json={"obs_a_id": obs_b["id"], "obs_b_id": obs_a1["id"]},
        headers=ws_b["headers"],
    )
    assert compare_b_a.status_code in (403, 404)

    stats_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_a}/statistics",
        headers=ws_b["headers"],
    )
    assert stats_resp.status_code in (403, 404)

    completeness_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_a}/completeness",
        headers=ws_b["headers"],
    )
    assert completeness_resp.status_code in (403, 404)


def test_viewer_cannot_write_but_can_read(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    set_user_role: Callable[..., Any],
) -> None:
    """VIEWER role has read-only access to material intelligence data."""
    ws = material_workspace(email="sec_viewer_ro@example.com")
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    set_user_role(ws["user_id"], UserRole.VIEWER)

    # Reads remain available
    assert (
        client.get(
            f"/api/v1/material-intelligence/profiles/{profile_id}",
            headers=ws["headers"],
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/material-intelligence/observations/{obs['id']}",
            headers=ws["headers"],
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
            headers=ws["headers"],
        ).status_code
        == 200
    )

    # Writes are forbidden
    assert (
        client.patch(
            f"/api/v1/material-intelligence/profiles/{profile_id}",
            json={"profile_name": "Viewer Edit"},
            headers=ws["headers"],
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
            json=_observation_payload(ws, profile_id),
            headers=ws["headers"],
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/material-intelligence/observations/{obs['id']}/review",
            headers=ws["headers"],
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
            headers=ws["headers"],
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/material-intelligence/observations/{obs['id']}/conditions",
            json={"temperature_celsius": 20.0},
            headers=ws["headers"],
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/material-intelligence/profiles",
            json=_profile_payload(ws, profile_name="Viewer Profile"),
            headers=ws["headers"],
        ).status_code
        == 403
    )


def test_analyst_and_operator_can_write_their_own_profiles(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """ANALYST and OPERATOR roles may create profiles and observations."""
    for role, email in (
        (UserRole.ANALYST, "sec_analyst_write@example.com"),
        (UserRole.OPERATOR, "sec_operator_write@example.com"),
    ):
        ws = material_workspace(email=email, role=role)
        profile_id = _create_profile(client, ws, name=f"{role.value} Owned Profile")
        obs = _create_observation(client, ws, profile_id)
        assert obs["property_name"] == "Density"

        patch_resp = client.patch(
            f"/api/v1/material-intelligence/profiles/{profile_id}",
            json={"description": f"Written by {role.value}"},
            headers=ws["headers"],
        )
        assert patch_resp.status_code == 200


def test_cross_tenant_evidence_provenance_is_rejected(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
    provenance_factory: Callable[..., dict[str, Any]],
) -> None:
    """Observations cannot link to evidence or extraction rows from another tenant."""
    ws_a = material_workspace(email="sec_evidence_a@example.com")
    ws_b = material_workspace(email="sec_evidence_b@example.com")
    profile_b = _create_profile(client, ws_b, name="Evidence Isolation")
    provenance_a = provenance_factory(
        organisation_id=ws_a["organisation_id"], user_id=ws_a["user_id"]
    )

    evidence_attempt = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_b}/observations",
        json=_observation_payload(
            ws_b,
            profile_b,
            evidence_record_id=str(provenance_a["evidence_record_id"]),
        ),
        headers=ws_b["headers"],
    )
    assert evidence_attempt.status_code in (403, 404)

    extraction_attempt = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_b}/observations",
        json=_observation_payload(
            ws_b,
            profile_b,
            extraction_version_id=str(provenance_a["extraction_version_id"]),
        ),
        headers=ws_b["headers"],
    )
    assert extraction_attempt.status_code in (403, 404)

    missing_attempt = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_b}/observations",
        json=_observation_payload(ws_b, profile_b, evidence_record_id=str(uuid4())),
        headers=ws_b["headers"],
    )
    assert missing_attempt.status_code == 404
