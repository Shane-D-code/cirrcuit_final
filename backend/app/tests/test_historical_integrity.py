"""Tests for historical integrity: observation versions, supersession and audit trail."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.material_property_observation import MaterialPropertyObservation
from app.models.observation_version import ObservationVersion


def _create_profile(
    client: TestClient, ws: dict[str, Any], name: str = "History Profile"
) -> str:
    resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json={
            "material_concept_id": str(ws["concept"].id),
            "profile_type": "ORGANISATION",
            "profile_name": name,
            "organisation_id": ws["organisation_id"],
        },
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _create_observation(
    client: TestClient,
    ws: dict[str, Any],
    profile_id: str,
    **overrides: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_profile_id": profile_id,
        "material_concept_id": str(ws["concept"].id),
        "property_definition_id": str(ws["definition"].id),
        "property_name": "Density",
        "raw_value": "2.5 g/cm3",
        "numeric_value": 2.5,
        "raw_unit": "g/cm3",
        "canonical_unit": "g/cm3",
        "measurement_basis": "as-received",
        "observation_status": "VERIFIED",
    }
    payload.update(overrides)
    resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=payload,
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_observation_version_creation(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Superseding an observation creates an immutable audit version."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    supersede_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "Corrected calibration factor"},
        headers=ws["headers"],
    )
    assert supersede_resp.status_code == 200, supersede_resp.text
    updated = supersede_resp.json()
    assert updated["is_superseded"] is True
    assert updated["superseded_by_version_id"] is not None
    assert updated["observation_status"] == "VERIFIED"

    versions_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/versions",
        headers=ws["headers"],
    )
    assert versions_resp.status_code == 200
    versions = versions_resp.json()
    assert len(versions) == 1
    version = versions[0]
    assert version["id"] == updated["superseded_by_version_id"]
    assert version["observation_id"] == obs["id"]
    assert version["version_number"] == 1
    assert version["raw_value"] == "2.5 g/cm3"
    assert version["numeric_value"] == 2.5
    assert version["correction_reason"] == "Corrected calibration factor"
    assert version["review_status"] == "VERIFIED"
    assert version["corrected_by_user_id"] == ws["user_id"]

    db_versions = list(
        db_session.scalars(
            select(ObservationVersion).where(
                ObservationVersion.observation_id == obs["id"]
            )
        ).all()
    )
    assert len(db_versions) == 1
    assert db_versions[0].correction_reason == "Corrected calibration factor"


def test_supersede_preserves_history(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Original observation values and status are preserved on supersession."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(
        client,
        ws,
        profile_id,
        raw_value="2.50 g/cm3 (original note)",
        numeric_value=2.5,
        observation_status="VERIFIED",
    )

    supersede = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "Original retained for audit"},
        headers=ws["headers"],
    )
    assert supersede.status_code == 200

    get_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200
    original = get_resp.json()
    assert original["raw_value"] == "2.50 g/cm3 (original note)"
    assert original["numeric_value"] == 2.5
    assert original["observation_status"] == "VERIFIED"
    assert original["is_superseded"] is True

    row = db_session.get(MaterialPropertyObservation, obs["id"])
    assert row is not None
    assert row.raw_value == "2.50 g/cm3 (original note)"
    assert row.is_superseded is True
    assert row.observation_status == "VERIFIED"


def test_supersede_creates_replacement_when_new_data_supplied(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Supplying new observation data creates a replacement while history stays intact."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    supersede = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={
            "correction_reason": "Re-measured after recalibration",
            "new_observation_data": {
                "raw_value": "2.62 g/cm3",
                "numeric_value": 2.62,
                "observation_status": "UNVERIFIED",
            },
        },
        headers=ws["headers"],
    )
    assert supersede.status_code == 200, supersede.text
    replacement = supersede.json()
    assert replacement["id"] != obs["id"]
    assert replacement["raw_value"] == "2.62 g/cm3"
    assert replacement["numeric_value"] == 2.62
    assert replacement["observation_status"] == "UNVERIFIED"
    assert replacement["is_superseded"] is False
    assert replacement["material_profile_id"] == profile_id

    original = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws["headers"],
    ).json()
    assert original["raw_value"] == "2.5 g/cm3"
    assert original["numeric_value"] == 2.5
    assert original["is_superseded"] is True

    versions = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/versions",
        headers=ws["headers"],
    ).json()
    assert len(versions) == 1
    assert versions[0]["raw_value"] == "2.5 g/cm3"


def test_multiple_supersessions_increment_versions(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Repeated supersessions append monotonically numbered versions."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    first = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "First correction"},
        headers=ws["headers"],
    )
    assert first.status_code == 200

    second = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "Second correction"},
        headers=ws["headers"],
    )
    assert second.status_code == 200
    assert (
        second.json()["superseded_by_version_id"]
        != first.json()["superseded_by_version_id"]
    )

    versions = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/versions",
        headers=ws["headers"],
    ).json()
    assert [v["version_number"] for v in versions] == [2, 1]
    assert [v["correction_reason"] for v in versions] == [
        "Second correction",
        "First correction",
    ]


def test_supersede_without_body_uses_default_reason(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Supersession works without a request body and records a default reason."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        headers=ws["headers"],
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_superseded"] is True

    versions = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/versions",
        headers=ws["headers"],
    ).json()
    assert versions[0]["correction_reason"] == "Observation superseded"


def test_version_captures_evidence_provenance(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    provenance_factory: Callable[..., dict[str, Any]],
) -> None:
    """Audit versions snapshot provenance identifiers from the observation."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    provenance = provenance_factory(
        organisation_id=ws["organisation_id"], user_id=ws["user_id"]
    )
    obs = _create_observation(
        client,
        ws,
        profile_id,
        evidence_record_id=str(provenance["evidence_record_id"]),
        extraction_version_id=str(provenance["extraction_version_id"]),
        source_type="EXTRACTION",
        test_standard="ASTM C188",
    )

    resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "Provenance retained"},
        headers=ws["headers"],
    )
    assert resp.status_code == 200, resp.text

    versions = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/versions",
        headers=ws["headers"],
    ).json()
    assert len(versions) == 1
    version = versions[0]
    assert version["evidence_id"] == str(provenance["evidence_record_id"])
    assert version["extraction_version_id"] == str(provenance["extraction_version_id"])
    assert version["source_type"] == "EXTRACTION"
    assert version["test_standard"] == "ASTM C188"
    assert version["organisation_id"] == ws["organisation_id"]
    assert version["created_at"]


def test_version_history_is_tenant_isolated(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Version history cannot be read or superseded across organisations."""
    ws_a = material_workspace(email="hist_iso_a@example.com")
    ws_b = material_workspace(email="hist_iso_b@example.com")
    profile_id = _create_profile(client, ws_a)
    obs = _create_observation(client, ws_a, profile_id)

    get_versions = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/versions",
        headers=ws_b["headers"],
    )
    assert get_versions.status_code in (403, 404)

    supersede = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "Cross-tenant attempt"},
        headers=ws_b["headers"],
    )
    assert supersede.status_code in (403, 404)
