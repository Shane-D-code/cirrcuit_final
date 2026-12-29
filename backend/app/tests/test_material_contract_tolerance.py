"""Additional contract-tolerance and validation tests for material intelligence."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.user import UserRole
from app.modules.material_intelligence.services.property_comparability import (
    ComparabilityResult,
    ComparisonContext,
    DimensionCompatibility,
    _get_conversion_factor,
    assess_comparability,
)


def _create_profile(
    client: TestClient, ws: dict[str, Any], name: str = "Contract Profile"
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
    **overrides: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "material_profile_id": profile_id,
        "material_concept_id": str(ws["concept"].id),
        "property_definition_id": str(ws["definition"].id),
        "property_name": "Moisture Content",
        "raw_value": "5.2 %",
        "numeric_value": 5.2,
        "canonical_unit": "percentage",
        "measurement_basis": "dry",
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


def _stats(
    client: TestClient,
    ws: dict[str, Any],
    profile_id: str,
    params: dict[str, str] | None = None,
) -> dict[str, Any]:
    resp = client.get(
        f"/api/v1/material-intelligence/profiles/{profile_id}/statistics",
        params=params or {},
        headers=ws["headers"],
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_statistics_minimum_sample_thresholds(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    for idx, value in enumerate(values):
        _create_obs(client, ws, profile_id, numeric_value=value, property_name="SiO2")
        stats = _stats(client, ws, profile_id)
        n = idx + 1
        assert stats["count"] == n
        assert stats["min"] == min(values[:n])
        assert stats["max"] == max(values[:n])
        if n < 2:
            assert stats["mean"] is None and stats["median"] is None
        else:
            assert abs(stats["mean"] - (sum(values[:n]) / n)) < 1e-9
            assert stats["median"] is not None
        if n < 3:
            assert stats["std_dev"] is None
        else:
            assert stats["std_dev"] is not None
        if n < 4:
            assert stats["iqr"] is None
        else:
            assert stats["iqr"] is not None
        if n < 5:
            assert all(v is None for v in stats["percentiles"].values())
            assert "percentiles" in stats["insufficient_statistics"]
        else:
            assert stats["percentiles"]["50"] == 30.0
            assert stats["insufficient_statistics"] == []


def test_statistics_never_mixes_properties_units_or_bases_and_discloses(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    # Best-represented property is SiO2 (3 % dry, 1 % wet, 1 g/kg dry, 1 MPa dry)
    for value in (5.0, 5.2, 5.4):
        _create_obs(
            client,
            ws,
            profile_id,
            numeric_value=value,
            property_name="SiO2",
            canonical_unit="%",
        )
    _create_obs(
        client,
        ws,
        profile_id,
        property_name="SiO2",
        raw_value="50 g/kg",
        numeric_value=50.0,
        canonical_unit="g/kg",
    )
    _create_obs(
        client,
        ws,
        profile_id,
        property_name="SiO2",
        raw_value="12 MPa",
        numeric_value=12.0,
        canonical_unit="MPa",
    )
    # Different property (should be excluded from SiO2 summary)
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=7.0,
        property_name="Density",
        canonical_unit="g/cm3",
    )
    # Different basis for SiO2 (should be excluded)
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=6.0,
        property_name="SiO2",
        canonical_unit="%",
        measurement_basis="wet",
    )

    stats = _stats(client, ws, profile_id)
    assert stats["property"] == "SiO2"
    assert stats["unit"] == "%"
    assert stats["count"] == 4
    assert abs(stats["mean"] - 5.15) < 1e-9
    assert stats["exclusion_breakdown"]["incompatible_property"] == 1
    assert stats["exclusion_breakdown"]["incompatible_units"] == 1
    assert stats["exclusion_breakdown"]["incompatible_measurement_basis"] == 1
    assert stats["excluded_count"] == 3
    assert set(stats["exclusion_reasons"]) == {
        "incompatible_property",
        "incompatible_units",
        "incompatible_measurement_basis",
    }
    assert stats["conversion_factors"][0]["from_unit"] == "g/kg"
    assert stats["conversion_factors"][0]["to_unit"] == "%"
    assert abs(stats["conversion_factors"][0]["factor"] - 0.1) < 1e-9


def test_statistics_status_alias_property_filter_sample_date_and_superseded(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    a = _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=5.0,
        sample_date="2026-01-15T00:00:00Z",
        observed_at="2026-06-01T00:00:00Z",
    )
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=5.4,
        sample_date="2026-02-15T00:00:00Z",
        observed_at="2026-06-01T00:00:00Z",
    )
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=9.0,
        observation_status="UNVERIFIED",
        sample_date="2026-02-15T00:00:00Z",
    )
    # Property definition targeted filter excludes another definition's observation.
    other_def = client.post(
        "/api/v1/material-intelligence/property-definitions",
        json={
            "property_code": f"OTHER_{uuid.uuid4().hex[:8]}",
            "preferred_name": "Other Property",
            "canonical_unit": "percentage",
            "measurement_dimension": "ratio",
        },
        headers=ws["headers"],
    ).json()
    _create_obs(
        client,
        ws,
        profile_id,
        numeric_value=99.0,
        property_definition_id=other_def["id"],
        property_name="Moisture Content",
    )

    by_sample_date = _stats(
        client,
        ws,
        profile_id,
        {"start_date": "2026-01-01T00:00:00Z", "end_date": "2026-02-01T00:00:00Z"},
    )
    assert by_sample_date["count"] == 1
    assert by_sample_date["min"] == 5.0

    unverified = _stats(client, ws, profile_id, {"status": "UNVERIFIED"})
    assert unverified["count"] == 1
    assert unverified["min"] == 9.0
    assert unverified["applicable_filters"]["status"] == "UNVERIFIED"

    filtered_prop = _stats(
        client,
        ws,
        profile_id,
        {"property_definition_id": str(ws["definition"].id)},
    )
    assert filtered_prop["count"] == 2
    assert filtered_prop["property_definition_id"] == str(ws["definition"].id)

    # Supersede one observation: it is excluded from counts and disclosed.
    resp = client.post(
        f"/api/v1/material-intelligence/observations/{a['id']}/supersede",
        json={"correction_reason": "superseded for stats test"},
        headers=ws["headers"],
    )
    assert resp.status_code == 200
    stats = _stats(client, ws, profile_id)
    # Remaining VERIFIED Moisture Content observations: the second sample-date
    # observation and the observation using the other property definition.
    assert stats["count"] == 2
    assert stats["exclusion_breakdown"]["superseded_observation"] == 1
    assert "superseded_observation" in stats["exclusion_reasons"]


def test_property_comparability_unit_aliases_methods_confidence_and_status() -> None:
    assert _get_conversion_factor("%", "g/100g") == 1.0
    assert _get_conversion_factor("%", "g/kg") == 10.0
    assert _get_conversion_factor("g/cm³", "kg/m³") == 1000.0

    a = {
        "property_name": "Moisture Content",
        "canonical_unit": "%",
        "numeric_value": 5.2,
        "measurement_basis": "dry",
        "confidence_score": 0.9,
        "observation_status": "VERIFIED",
    }
    b = {
        "property_name": "Moisture Content",
        "canonical_unit": "g/100g",
        "numeric_value": 5.0,
        "measurement_basis": "dry",
        "confidence_score": 0.9,
        "observation_status": "VERIFIED",
    }
    converted = assess_comparability(a, b)
    assert converted.result == ComparabilityResult.COMPARABLE_AFTER_CONVERSION
    assert converted.dimension_compat == DimensionCompatibility.CONVERTIBLE
    assert converted.conversion_factor == 1.0

    # Different test methods/standards are conditionally comparable.
    c = {**b, "measurement_method": "Oven drying", "test_standard": "ASTM D2216"}
    d = {**b, "measurement_method": "Karl Fischer", "test_standard": "ISO 760"}
    conditional = assess_comparability(c, d)
    assert conditional.result == ComparabilityResult.CONDITIONALLY_COMPARABLE
    assert conditional.conditions_match is False
    assert "measurement_method" in conditional.reason
    allowed = assess_comparability(
        c, d, ComparisonContext(allow_different_conditions=True)
    )
    assert allowed.result == ComparabilityResult.DIRECTLY_COMPARABLE

    low_conf = assess_comparability(
        {**b, "confidence_score": 0.5}, a, ComparisonContext(minimum_confidence=0.8)
    )
    assert low_conf.result == ComparabilityResult.NOT_COMPARABLE
    assert "confidence" in low_conf.reason.lower()

    rejected = assess_comparability({**a, "observation_status": "REJECTED"}, b)
    assert rejected.result == ComparabilityResult.NOT_COMPARABLE
    assert "rejected" in rejected.reason.lower()

    superseded = assess_comparability({**a, "is_superseded": True}, b)
    assert superseded.result in {
        ComparabilityResult.DIRECTLY_COMPARABLE,
        ComparabilityResult.COMPARABLE_AFTER_CONVERSION,
    }
    assert any("superseded" in note.lower() for note in superseded.notes)


def test_ontology_endpoints_create_list_validate_and_roles(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    suffix = uuid.uuid4().hex[:10]
    concept_resp = client.post(
        "/api/v1/material-intelligence/material-concepts",
        json={
            "canonical_code": f"FLY-{suffix}",
            "preferred_name": "Fly Ash",
            "material_type": "Combustion Residue",
        },
        headers=ws["headers"],
    )
    assert concept_resp.status_code == 201, concept_resp.text
    assert concept_resp.json()["canonical_code"] == f"FLY-{suffix}"

    duplicate = client.post(
        "/api/v1/material-intelligence/material-concepts",
        json={"canonical_code": f"FLY-{suffix}", "preferred_name": "Duplicate"},
        headers=ws["headers"],
    )
    assert duplicate.status_code == 409

    listing = client.get(
        "/api/v1/material-intelligence/material-concepts",
        params={"search": suffix},
        headers=ws["headers"],
    )
    assert listing.status_code == 200
    assert any(c["canonical_code"] == f"FLY-{suffix}" for c in listing.json())

    definition_resp = client.post(
        "/api/v1/material-intelligence/property-definitions",
        json={
            "property_code": f"PROP-{suffix}",
            "preferred_name": "Loss on Ignition",
            "canonical_unit": "%",
            "measurement_dimension": "ratio",
            "valid_measurement_units": ["%", "g/100g"],
        },
        headers=ws["headers"],
    )
    assert definition_resp.status_code == 201, definition_resp.text
    assert definition_resp.json()["canonical_unit"] == "%"

    duplicate_def = client.post(
        "/api/v1/material-intelligence/property-definitions",
        json={"property_code": f"PROP-{suffix}", "preferred_name": "Duplicate"},
        headers=ws["headers"],
    )
    assert duplicate_def.status_code == 409

    defs = client.get(
        "/api/v1/material-intelligence/property-definitions",
        params={"search": suffix},
        headers=ws["headers"],
    )
    assert defs.status_code == 200
    assert any(d["property_code"] == f"PROP-{suffix}" for d in defs.json())

    # Viewer can read ontology but cannot write it.
    viewer_ws = material_workspace(role=UserRole.VIEWER)
    viewer_read = client.get(
        "/api/v1/material-intelligence/property-definitions",
        headers=viewer_ws["headers"],
    )
    assert viewer_read.status_code == 200
    viewer_write = client.post(
        "/api/v1/material-intelligence/property-definitions",
        json={
            "property_code": f"VIEWER-{suffix}",
            "preferred_name": "Denied",
        },
        headers=viewer_ws["headers"],
    )
    assert viewer_write.status_code == 403


def test_profile_blank_name_list_default_and_observation_input_validation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    blank = client.post(
        "/api/v1/material-intelligence/profiles",
        json={
            "material_concept_id": str(ws["concept"].id),
            "profile_type": "ORGANISATION",
            "profile_name": "   ",
            "organisation_id": ws["organisation_id"],
        },
        headers=ws["headers"],
    )
    assert blank.status_code == 422

    profiles = client.get(
        "/api/v1/material-intelligence/profiles", headers=ws["headers"]
    )
    assert profiles.status_code == 200
    assert profiles.json()["page_size"] == 50

    profile_id = _create_profile(client, ws)
    bad_conf = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json={
            "material_profile_id": profile_id,
            "material_concept_id": str(ws["concept"].id),
            "property_definition_id": str(ws["definition"].id),
            "property_name": "Moisture",
            "raw_value": "5%",
            "confidence_score": 1.5,
        },
        headers=ws["headers"],
    )
    assert bad_conf.status_code == 422

    bad_basis = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json={
            "material_profile_id": profile_id,
            "material_concept_id": str(ws["concept"].id),
            "property_definition_id": str(ws["definition"].id),
            "property_name": "Moisture",
            "raw_value": "5%",
            "measurement_basis": "oven-fresh",
        },
        headers=ws["headers"],
    )
    assert bad_basis.status_code == 422

    missing_condition = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json={
            "material_profile_id": profile_id,
            "material_concept_id": str(ws["concept"].id),
            "property_definition_id": str(ws["definition"].id),
            "property_name": "Moisture",
            "raw_value": "5%",
            "measurement_condition_id": str(uuid.uuid4()),
        },
        headers=ws["headers"],
    )
    assert missing_condition.status_code == 404

    obs = _create_obs(client, ws, profile_id)
    # Another profile's condition cannot be referenced from a new observation.
    other_profile = _create_profile(client, ws, "Other Profile")
    other_obs = _create_obs(client, ws, other_profile)
    condition = client.post(
        f"/api/v1/material-intelligence/observations/{other_obs['id']}/conditions",
        json={"temperature_celsius": 20.0},
        headers=ws["headers"],
    )
    assert condition.status_code == 201
    wrong_condition = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json={
            "material_profile_id": profile_id,
            "material_concept_id": str(ws["concept"].id),
            "property_definition_id": str(ws["definition"].id),
            "property_name": "Moisture",
            "raw_value": "5%",
            "measurement_condition_id": condition.json()["id"],
        },
        headers=ws["headers"],
    )
    assert wrong_condition.status_code == 422

    # Supersede replacement provenance is also tenant validated.
    sup = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/supersede",
        json={"new_observation_data": {"raw_value": "5%"}},
        headers=ws["headers"],
    )
    assert sup.status_code == 200


def test_review_accepts_json_body_and_records_review_event(
    client: TestClient,
    db_session: Session,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs = _create_obs(client, ws, profile_id, observation_status="UNVERIFIED")
    submit = client.patch(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        headers=ws["headers"],
    )
    assert submit.status_code == 200
    assert submit.json()["observation_status"] == "PENDING_REVIEW"

    confirm = client.patch(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        json={"confirmed": True, "review_notes": "Checked against lab report"},
        headers=ws["headers"],
    )
    assert confirm.status_code == 200
    assert confirm.json()["observation_status"] == "VERIFIED"

    rows = db_session.execute(
        text(
            "SELECT review_action, review_notes FROM observation_reviews "
            "WHERE observation_id = :obs ORDER BY review_date ASC"
        ),
        {"obs": obs["id"]},
    ).all()
    assert len(rows) == 2
    assert rows[0][0] == "UNVERIFIED_TO_PENDING_REVIEW"
    assert rows[1][0] == "PENDING_REVIEW_TO_VERIFIED"
    assert rows[1][1] == "Checked against lab report"

    reject = client.patch(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        json={"confirmed": False, "review_notes": "Unreadable scan"},
        headers=ws["headers"],
    )
    assert reject.status_code == 200
    assert reject.json()["observation_status"] == "REJECTED"

    reopen = client.post(
        f"/api/v1/material-intelligence/observations/{obs['id']}/review",
        json={"action": "reopen"},
        headers=ws["headers"],
    )
    assert reopen.status_code == 200
    assert reopen.json()["observation_status"] == "PENDING_REVIEW"


def test_property_validation_outcomes_and_reliability_classification(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    suffix = uuid.uuid4().hex[:8]
    definition = client.post(
        "/api/v1/material-intelligence/property-definitions",
        json={
            "property_code": f"COND-{suffix}",
            "preferred_name": "Condition Dependent Moisture",
            "canonical_unit": "%",
            "measurement_dimension": "ratio",
            "is_condition_dependent": True,
            "valid_measurement_units": ["%", "g/100g", "g/kg"],
            "min_value": 0.0,
            "max_value": 100.0,
        },
        headers=ws["headers"],
    )
    assert definition.status_code == 201, definition.text
    definition_id = definition.json()["id"]

    # An anomalous but numeric value is flagged, not rejected as invalid.
    high = _create_obs(
        client,
        ws,
        profile_id,
        property_definition_id=definition_id,
        property_name="Condition Dependent Moisture",
        raw_value="120 %",
        numeric_value=120.0,
        canonical_unit="%",
        measurement_basis="dry",
        source_type="PRIMARY_LAB_REPORT",
    )
    # A condition-dependent property without detailed conditions requires review.
    assert high["validation_outcome"] == "REQUIRES_REVIEW"
    assert high["source_reliability_classification"] == "PRIMARY_LAB_REPORT"
    condition = client.post(
        f"/api/v1/material-intelligence/observations/{high['id']}/conditions",
        json={"temperature_celsius": 105.0, "dry_wet_basis": "dry"},
        headers=ws["headers"],
    )
    assert condition.status_code == 201, condition.text
    refreshed = client.get(
        f"/api/v1/material-intelligence/observations/{high['id']}",
        headers=ws["headers"],
    ).json()
    assert refreshed["validation_outcome"] == "VALID_WITH_WARNINGS"
    assert refreshed["validation_warnings"]

    # Condition-dependent property without a basis is invalid.
    missing_basis = _create_obs(
        client,
        ws,
        profile_id,
        property_definition_id=definition_id,
        property_name="Condition Dependent Moisture",
        raw_value="5 %",
        numeric_value=5.0,
        canonical_unit="%",
        measurement_basis=None,
    )
    assert missing_basis["validation_outcome"] == "INVALID"
    assert any("basis" in msg.lower() for msg in missing_basis["validation_messages"])

    # Dimensionally incompatible units are invalid.
    bad_unit = _create_obs(
        client,
        ws,
        profile_id,
        property_definition_id=definition_id,
        property_name="Condition Dependent Moisture",
        raw_value="12 MPa",
        numeric_value=12.0,
        canonical_unit="MPa",
        measurement_basis="dry",
    )
    assert bad_unit["validation_outcome"] == "INVALID"
    assert any("incompatible" in msg.lower() for msg in bad_unit["validation_messages"])

    endpoint = client.post(
        f"/api/v1/material-intelligence/observations/{high['id']}/validate",
        headers=ws["headers"],
    )
    assert endpoint.status_code == 200, endpoint.text
    body = endpoint.json()
    assert body["validation_outcome"] == "VALID_WITH_WARNINGS"
    assert body["source_reliability_classification"] == "PRIMARY_LAB_REPORT"
