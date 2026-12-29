"""Tests for material profile variability statistics and completeness assessment."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any
from uuid import uuid4

from fastapi.testclient import TestClient

from app.modules.material_intelligence.services.material_intelligence_service import (
    MaterialIntelligenceService,
)


def _create_profile(
    client: TestClient, ws: dict[str, Any], name: str = "Statistics Profile"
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


def _create_obs(
    client: TestClient,
    ws: dict[str, Any],
    profile_id: str,
    *,
    numeric_value: float | None,
    status: str = "VERIFIED",
    property_name: str = "Moisture Content",
    unit: str | None = "percentage",
    basis: str | None = "dry",
    text_value: str | None = None,
    observed_at: str | None = None,
    method: str | None = None,
    standard: str | None = None,
    evidence_record_id: str | None = None,
    extraction_version_id: str | None = None,
    facility_reference: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_profile_id": profile_id,
        "material_concept_id": str(ws["concept"].id),
        "property_definition_id": str(ws["definition"].id),
        "property_name": property_name,
        "raw_value": (
            f"{numeric_value} {unit or ''}".strip()
            if numeric_value is not None
            else (text_value or "qualitative")
        ),
        "numeric_value": numeric_value,
        "canonical_unit": unit,
        "measurement_basis": basis,
        "observation_status": status,
    }
    if text_value is not None:
        payload["text_value"] = text_value
    if observed_at is not None:
        payload["observed_at"] = observed_at
    if method is not None:
        payload["measurement_method"] = method
    if standard is not None:
        payload["test_standard"] = standard
    if evidence_record_id is not None:
        payload["evidence_record_id"] = evidence_record_id
    if extraction_version_id is not None:
        payload["extraction_version_id"] = extraction_version_id
    if facility_reference is not None:
        payload["facility_reference"] = facility_reference

    resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=payload,
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _add_condition(client: TestClient, ws: dict[str, Any], observation_id: str) -> None:
    resp = client.post(
        f"/api/v1/material-intelligence/observations/{observation_id}/conditions",
        json={
            "temperature_celsius": 21.0,
            "pressure_pa": 101325.0,
            "dry_wet_basis": "dry",
            "test_method": "Oven drying",
            "testing_standard": "ASTM D2216",
        },
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text


def test_statistics_no_observations(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Statistics for a profile without observations disclose the empty sample."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["count"] == 0
    assert stats["observation_count"] == 0
    assert stats["excluded_count"] == 0
    assert stats["min"] is None
    assert stats["max"] is None
    assert stats["mean"] is None
    assert stats["median"] is None
    assert stats["std_dev"] is None
    assert stats["iqr"] is None
    assert stats["percentiles"] == {}
    assert stats["sample_exclusion_reason"] == "no_numeric_observations"
    assert stats["statistical_method"] == "descriptive_statistics_sample"


def test_statistics_single_observation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Single numeric observation computes point statistics without sample std dev."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    _create_obs(client, ws, profile_id, numeric_value=5.2)

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["count"] == 1
    assert stats["observation_count"] == 1
    assert stats["min"] == 5.2
    assert stats["max"] == 5.2
    assert stats["mean"] is None
    assert stats["median"] is None
    assert stats["std_dev"] is None
    assert stats["iqr"] is None
    assert set(stats["insufficient_statistics"]) == {
        "mean",
        "median",
        "std_dev",
        "iqr",
        "percentiles",
    }
    assert all(value is None for value in stats["percentiles"].values())
    assert "Insufficient sample count" in stats["note"]
    assert stats["property"] == "Moisture Content"
    assert stats["unit"] == "percentage"
    assert stats["measurement_basis"] == "dry"
    assert stats["applicable_filters"]["status"] == "VERIFIED"


def test_statistics_multiple_observations(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Descriptive statistics use the documented sample formulas."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    values = [4.2, 4.8, 5.0, 5.5, 6.2]
    for value in values:
        _create_obs(client, ws, profile_id, numeric_value=value)

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["count"] == len(values)
    assert stats["min"] == min(values)
    assert stats["max"] == max(values)
    mean = sum(values) / len(values)
    assert abs(stats["mean"] - mean) < 0.001
    assert abs(stats["median"] - 5.0) < 0.001
    expected_var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    expected_std = math.sqrt(expected_var)
    assert abs(stats["std_dev"] - expected_std) < 0.01
    # Linear interpolation: p25 = 4.8, p75 = 5.5
    assert abs(stats["iqr"] - 0.7) < 0.001


def test_statistics_percentiles(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Percentile estimates use linear interpolation across the sample."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    for value in range(10, 101, 10):
        _create_obs(client, ws, profile_id, numeric_value=float(value))

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    stats = resp.json()
    for key in ("10", "25", "50", "75", "90"):
        assert key in stats["percentiles"]
    assert abs(stats["percentiles"]["50"] - 55.0) < 0.1
    assert abs(stats["percentiles"]["25"] - 32.5) < 0.1
    assert abs(stats["percentiles"]["75"] - 77.5) < 0.1
    assert abs(stats["percentiles"]["10"] - 19.0) < 0.1
    assert abs(stats["percentiles"]["90"] - 91.0) < 0.1


def test_statistics_disclose_sample_counts_and_exclusions(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Non-numeric observations are excluded with explicit disclosure."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    for value in [4.2, 4.8, 5.0, 5.5, 6.2]:
        _create_obs(client, ws, profile_id, numeric_value=value)
    _create_obs(client, ws, profile_id, numeric_value=None, text_value="qualitative")

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["count"] == 5
    assert stats["observation_count"] == 5
    assert stats["excluded_count"] == 0
    assert stats["sample_exclusion_reason"] is None
    assert stats["exclusion_reasons"] == []

    # Add an UNVERIFIED numeric observation: excluded from VERIFIED statistics.
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=99.0,
        status="UNVERIFIED",
    )
    resp2 = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws["headers"],
    )
    stats2 = resp2.json()
    assert stats2["count"] == 5
    assert stats2["excluded_count"] == 1
    assert stats2["sample_exclusion_reason"] == "excluded_by_filters"
    assert stats2["exclusion_reasons"] == ["excluded_by_filters"]


def test_statistics_filters_measurement_basis_time_and_status(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Statistics apply and disclose measurement basis, time window and status filters."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=5.0,
        basis="dry",
        observed_at="2026-01-01T00:00:00Z",
    )
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=7.0,
        basis="wet",
        observed_at="2026-06-01T00:00:00Z",
    )
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=8.0,
        basis="dry",
        status="UNVERIFIED",
        observed_at="2026-06-01T00:00:00Z",
    )

    dry = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        params={"measurement_basis": "dry"},
        headers=ws["headers"],
    )
    assert dry.status_code == 200
    dry_stats = dry.json()
    assert dry_stats["count"] == 1
    assert dry_stats["min"] == 5.0
    assert dry_stats["max"] == 5.0
    assert dry_stats["mean"] is None
    assert "mean" in dry_stats["insufficient_statistics"]
    assert dry_stats["applicable_filters"]["measurement_basis"] == "dry"

    windowed = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        params={"start_date": "2026-05-01T00:00:00Z"},
        headers=ws["headers"],
    )
    assert windowed.status_code == 200
    window_stats = windowed.json()
    assert window_stats["count"] == 1
    assert window_stats["min"] == 7.0
    assert window_stats["mean"] is None
    assert window_stats["time_window"]["start"].startswith("2026-05-01")

    unverified = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        params={"status_filter": "UNVERIFIED"},
        headers=ws["headers"],
    )
    assert unverified.status_code == 200
    assert unverified.json()["count"] == 1
    assert unverified.json()["min"] == 8.0
    assert unverified.json()["mean"] is None

    # Filtering by another organisation excludes every observation.
    other_org = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        params={"organisation_id": str(uuid4())},
        headers=ws["headers"],
    )
    assert other_org.status_code == 200
    other_stats = other_org.json()
    assert other_stats["count"] == 0
    assert other_stats["excluded_count"] == 3
    assert (
        other_stats["sample_exclusion_reason"] == "all_observations_excluded_by_filters"
    )


def test_completeness_empty_profile(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """A profile with no observations scores zero and reports dimensions."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/completeness",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    completeness = resp.json()
    assert completeness["completeness_score"] == 0.0
    assert completeness["max_score"] == 100.0
    assert completeness["profile_type"] == "ORGANISATION"
    assert completeness["total_observations"] == 0
    assert completeness["verified_observations"] == 0
    assert completeness["verification_rate"] == 0.0
    assert "completeness_factors" in completeness
    for dimension in (
        "chemical_composition",
        "physical_properties",
        "functional_properties",
        "operational_characteristics",
        "measurement_methods",
        "provenance",
        "measurement_conditions",
    ):
        assert completeness["dimensions"][dimension] is False


def test_completeness_with_evidence_and_conditions(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    provenance_factory: Callable[..., dict[str, Any]],
) -> None:
    """Complete, verified, evidence-backed observations score 100."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    prov1 = provenance_factory(
        organisation_id=ws["organisation_id"], user_id=ws["user_id"]
    )
    prov2 = provenance_factory(
        organisation_id=ws["organisation_id"], user_id=ws["user_id"]
    )

    obs1 = _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=5.2,
        property_name="Moisture Content",
        method="Oven drying",
        standard="ASTM D2216",
        evidence_record_id=str(prov1["evidence_record_id"]),
        extraction_version_id=str(prov1["extraction_version_id"]),
        facility_reference="Plant 1",
    )
    obs2 = _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=45.0,
        property_name="Chemical Composition",
        method="XRF",
        standard="ASTM C114",
        evidence_record_id=str(prov2["evidence_record_id"]),
        extraction_version_id=str(prov2["extraction_version_id"]),
    )
    _add_condition(client, ws, obs1["id"])
    _add_condition(client, ws, obs2["id"])

    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/completeness",
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    completeness = resp.json()
    assert completeness["total_observations"] == 2
    assert completeness["verified_observations"] == 2
    assert completeness["verification_rate"] == 100.0
    assert completeness["observations_with_measurement_conditions"] == 2
    assert completeness["observations_with_evidence_linkage"] == 2
    assert completeness["observations_with_extraction_version"] == 2
    assert completeness["completeness_score"] == 100.0
    dims = completeness["dimensions"]
    assert dims["chemical_composition"] is True
    assert dims["physical_properties"] is True
    assert dims["measurement_methods"] is True
    assert dims["provenance"] is True
    assert dims["measurement_conditions"] is True
    assert dims["operational_characteristics"] is True


def test_statistics_and_completeness_cross_tenant(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Statistics and completeness are organisation-isolated."""
    ws_a = material_workspace(email="stats_iso_a@example.com")
    ws_b = material_workspace(email="stats_iso_b@example.com")
    profile_id = _create_profile(client, ws_a)

    stats_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        headers=ws_b["headers"],
    )
    assert stats_resp.status_code in (403, 404)

    comp_resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/completeness",
        headers=ws_b["headers"],
    )
    assert comp_resp.status_code in (403, 404)

    missing_stats = client.get(
        f"/api/v1/material-intelligence/profiles/{uuid4()}/statistics",
        headers=ws_a["headers"],
    )
    assert missing_stats.status_code == 404


def test_service_statistics_directly(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
    db_session: Any,
) -> None:
    """The service-level statistics API is usable directly in-process."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    _create_obs(client, ws, profile_id, numeric_value=2.5)

    service = MaterialIntelligenceService(db_session)
    stats = service.get_statistics(profile_id)
    assert stats["count"] == 1
    assert stats["min"] == 2.5
    assert stats["max"] == 2.5
    assert stats["mean"] is None
