"""Tests for scientific material property observations (Batch 03 Prompt 02)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.material_property_observation import MaterialPropertyObservation
from app.models.user import UserRole
from app.schemas.material_property_observation import (
    MaterialPropertyObservationRead,
    MaterialPropertyObservationSummary,
)
from app.schemas.observation_version import ObservationReviewStatus


def _create_profile(
    client: TestClient,
    ws: dict[str, Any],
    *,
    profile_type: str = "ORGANISATION",
    name: str = "Observation Test Profile",
) -> str:
    payload = {
        "material_concept_id": str(ws["concept"].id),
        "profile_type": profile_type,
        "profile_name": name,
        "organisation_id": None
        if profile_type == "GLOBAL_REFERENCE"
        else ws["organisation_id"],
    }
    resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=payload,
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _observation_payload(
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


def test_observation_creation(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """A scientific observation is created with raw and normalised values preserved."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)

    created = _create_observation(
        client,
        ws,
        profile_id,
        raw_value="2.50 g/cm3",
        numeric_value=2.5,
        normalised_value=2.5,
        confidence_score=0.95,
    )
    assert created["property_name"] == "Density"
    assert created["raw_value"] == "2.50 g/cm3"
    assert created["numeric_value"] == 2.5
    assert created["normalised_value"] == 2.5
    assert created["measurement_basis"] == "as-received"
    assert created["observation_status"] == "VERIFIED"
    assert created["organisation_id"] == ws["organisation_id"]
    assert created["is_superseded"] is False
    assert created["confidence_score"] == 0.95
    MaterialPropertyObservationRead.model_validate(created)

    row = db_session.get(MaterialPropertyObservation, created["id"])
    assert row is not None
    assert row.raw_value == "2.50 g/cm3"
    assert row.property_name == "Density"

    get_resp = client.get(
        f"/api/v1/material-intelligence/observations/{created['id']}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["raw_value"] == "2.50 g/cm3"

    list_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        headers=ws["headers"],
    )
    assert list_resp.status_code == 200
    assert [o["id"] for o in list_resp.json()] == [created["id"]]


def test_observation_qualitative_values(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Observations support qualitative text and boolean values."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)

    text_obs = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Visual Appearance",
        raw_value="fine grey powder",
        numeric_value=None,
        canonical_unit=None,
        raw_unit=None,
        text_value="fine grey powder",
    )
    assert text_obs["text_value"] == "fine grey powder"
    assert text_obs["numeric_value"] is None

    bool_obs = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Magnetic",
        raw_value="true",
        numeric_value=None,
        canonical_unit=None,
        raw_unit=None,
        boolean_value=True,
    )
    assert bool_obs["boolean_value"] is True


def test_observation_with_measurement_condition(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Measurement conditions are first-class and attached to an observation."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    condition_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/conditions",
        json={
            "temperature_celsius": 22.5,
            "pressure_pa": 101325.0,
            "moisture_basis": "dry",
            "dry_wet_basis": "dry",
            "sample_preparation": "Oven dried at 105C for 24h",
            "test_method": "Pycnometry",
            "testing_standard": "ASTM C188",
            "instrument_or_laboratory": "Lab A",
        },
        headers=ws["headers"],
    )
    assert condition_resp.status_code == 201, condition_resp.text
    condition = condition_resp.json()
    assert condition["temperature_celsius"] == 22.5
    assert condition["dry_wet_basis"] == "dry"
    assert condition["test_method"] == "Pycnometry"

    get_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200
    body = get_resp.json()
    assert body["measurement_condition_id"] == condition["id"]
    assert body["measurement_condition"] is not None
    assert body["measurement_condition"]["testing_standard"] == "ASTM C188"

    cond_get = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}/conditions",
        headers=ws["headers"],
    )
    assert cond_get.status_code == 200
    assert cond_get.json()["id"] == condition["id"]


def test_observation_status_transitions(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Review workflow advances UNVERIFIED -> PENDING_REVIEW -> VERIFIED and supports explicit decisions."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id, observation_status="UNVERIFIED")
    assert obs["observation_status"] == "UNVERIFIED"

    pending = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        headers=ws["headers"],
    )
    assert pending.status_code == 200, pending.text
    assert pending.json()["observation_status"] == "PENDING_REVIEW"

    verified = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        headers=ws["headers"],
    )
    assert verified.status_code == 200
    assert verified.json()["observation_status"] == "VERIFIED"

    rejected = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        params={"confirmed": "false"},
        headers=ws["headers"],
    )
    assert rejected.status_code == 200
    assert rejected.json()["observation_status"] == "REJECTED"

    reconfirmed = client.patch(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        params={"confirmed": "true"},
        headers=ws["headers"],
    )
    assert reconfirmed.status_code == 200
    assert reconfirmed.json()["observation_status"] == "VERIFIED"


def test_observation_evidence_linkage(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    provenance_factory: Callable[..., dict[str, Any]],
) -> None:
    """Observations retain explicit evidence and extraction provenance links."""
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
        sample_identifier="SAMPLE-001",
        sample_date="2026-01-15T00:00:00Z",
        measurement_date="2026-01-16T09:30:00Z",
    )
    assert obs["evidence_record_id"] == str(provenance["evidence_record_id"])
    assert obs["extraction_version_id"] == str(provenance["extraction_version_id"])
    assert obs["source_type"] == "EXTRACTION"
    assert obs["sample_identifier"] == "SAMPLE-001"
    assert obs["sample_date"].startswith("2026-01-15")
    assert obs["measurement_date"].startswith("2026-01-16")

    get_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws["headers"],
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["evidence_record_id"] == str(
        provenance["evidence_record_id"]
    )


def test_observation_read_schema(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Observation read responses expose the full scientific schema."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_observation(
        client,
        ws,
        profile_id,
        observed_at="2026-02-01T12:00:00Z",
        measurement_method="Gas pycnometer",
        test_standard="ASTM C188",
        facility_reference="Plant 2",
    )

    read_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws["headers"],
    )
    assert read_resp.status_code == 200
    body = read_resp.json()
    for key in (
        "id",
        "material_profile_id",
        "material_concept_id",
        "property_definition_id",
        "property_name",
        "canonical_property",
        "raw_value",
        "numeric_value",
        "text_value",
        "boolean_value",
        "raw_unit",
        "canonical_unit",
        "normalised_value",
        "measurement_basis",
        "measurement_method",
        "test_standard",
        "sample_identifier",
        "sample_date",
        "measurement_date",
        "observed_at",
        "source_type",
        "evidence_record_id",
        "extraction_version_id",
        "organisation_id",
        "facility_reference",
        "observation_status",
        "confidence_score",
        "measurement_condition_id",
        "is_superseded",
        "superseded_by_version_id",
        "created_at",
        "updated_at",
    ):
        assert key in body, f"missing key {key}"
    assert body["measurement_method"] == "Gas pycnometer"
    assert body["test_standard"] == "ASTM C188"
    assert body["facility_reference"] == "Plant 2"
    assert body["observed_at"].startswith("2026-02-01")
    MaterialPropertyObservationRead.model_validate(body)

    summary = MaterialPropertyObservationSummary(
        id=body["id"],
        property_name=body["property_name"],
        raw_value=body["raw_value"],
        canonical_unit=body["canonical_unit"],
        observation_status=body["observation_status"],
        confidence_score=body["confidence_score"],
        verified=body["observation_status"] == ObservationReviewStatus.VERIFIED.value,
    )
    assert summary.verified is True


def test_observation_measurement_basis_values(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """All documented measurement bases are accepted and preserved."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    for basis in ["dry", "wet", "as-received", "other"]:
        obs = _create_observation(
            client, ws, profile_id, measurement_basis=basis, property_name=f"P-{basis}"
        )
        assert obs["measurement_basis"] == basis


def test_observation_list_status_filter(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Listing observations can be filtered by review status."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    v = _create_observation(client, ws, profile_id, observation_status="VERIFIED")
    u = _create_observation(client, ws, profile_id, observation_status="UNVERIFIED")

    verified_only = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        params={"status": "VERIFIED"},
        headers=ws["headers"],
    )
    assert verified_only.status_code == 200
    ids = {o["id"] for o in verified_only.json()}
    assert ids == {v["id"]}
    assert u["id"] not in ids


def test_observation_unknown_references(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Missing material concept or property definition references are rejected."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)

    bad_concept = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=_observation_payload(ws, profile_id, material_concept_id=str(uuid4())),
        headers=ws["headers"],
    )
    assert bad_concept.status_code == 404
    assert bad_concept.json()["error"]["code"] == "material_concept_not_found"

    bad_definition = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=_observation_payload(ws, profile_id, property_definition_id=str(uuid4())),
        headers=ws["headers"],
    )
    assert bad_definition.status_code == 404
    assert bad_definition.json()["error"]["code"] == "property_definition_not_found"


def test_observation_organisation_isolation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Observations and profiles cannot be accessed across organisations."""
    ws_a = material_workspace(email="obs_iso_a@example.com")
    ws_b = material_workspace(email="obs_iso_b@example.com")
    profile_id = _create_profile(client, ws_a)
    obs = _create_observation(client, ws_a, profile_id)

    list_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        headers=ws_b["headers"],
    )
    assert list_resp.status_code in (403, 404)

    get_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws_b["headers"],
    )
    assert get_resp.status_code in (403, 404)

    create_resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=_observation_payload(ws_b, profile_id),
        headers=ws_b["headers"],
    )
    assert create_resp.status_code in (403, 404)

    condition_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/conditions",
        json={"temperature_celsius": 20.0},
        headers=ws_b["headers"],
    )
    assert condition_resp.status_code in (403, 404)


def test_observation_write_permissions(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    set_user_role: Callable[..., Any],
) -> None:
    """Viewers can read observations but cannot create or mutate them."""
    ws = material_workspace(email="obs_perm_viewer@example.com")
    profile_id = _create_profile(client, ws)
    obs = _create_observation(client, ws, profile_id)

    # Demote the user to VIEWER after provisioning data.
    set_user_role(ws["user_id"], UserRole.VIEWER)

    read_resp = client.get(
        f"/api/v1/material-intelligence/observations/{obs['id']}",
        headers=ws["headers"],
    )
    assert read_resp.status_code == 200

    create_resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=_observation_payload(ws, profile_id),
        headers=ws["headers"],
    )
    assert create_resp.status_code == 403

    review_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        headers=ws["headers"],
    )
    assert review_resp.status_code == 403

    supersede_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"correction_reason": "viewer attempt"},
        headers=ws["headers"],
    )
    assert supersede_resp.status_code == 403


def test_observation_global_reference_read_only_for_writes(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Global reference profiles accept reads from all but writes only from admins."""
    admin_ws = material_workspace(email="global_obs_admin@example.com")
    analyst_ws = material_workspace(
        email="global_obs_analyst@example.com", role=UserRole.ANALYST
    )
    profile_id = _create_profile(
        client, admin_ws, profile_type="GLOBAL_REFERENCE", name="Global Ref Obs"
    )
    obs = _create_observation(client, admin_ws, profile_id)

    # Analyst can read global reference observations
    read_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        headers=analyst_ws["headers"],
    )
    assert read_resp.status_code == 200

    # Analyst cannot create observations against a global reference profile
    write_resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=_observation_payload(analyst_ws, profile_id),
        headers=analyst_ws["headers"],
    )
    assert write_resp.status_code == 403

    # Analyst cannot review global reference observations
    review_resp = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        headers=analyst_ws["headers"],
    )
    assert review_resp.status_code in (403, 404)
