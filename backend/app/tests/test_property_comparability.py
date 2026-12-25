"""Tests for the property comparability engine (Batch 03 Prompt 02)."""

from __future__ import annotations

from typing import Any, Callable
from uuid import uuid4

from fastapi.testclient import TestClient

from app.modules.material_intelligence.services.property_comparability import (
    ComparabilityResult,
    ComparisonContext,
    DimensionCompatibility,
    _check_dimension_compatibility,
    _check_unit_compatibility,
    _get_conversion_factor,
    assess_comparability,
)


def _create_profile(
    client: TestClient, ws: dict[str, Any], name: str = "Comparability Profile"
) -> str:
    payload = {
        "material_concept_id": str(ws["concept"].id),
        "profile_type": "ORGANISATION",
        "profile_name": name,
        "organisation_id": ws["organisation_id"],
    }
    resp = client.post(
        "/api/v1/material-intelligence/profiles",
        json=payload,
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _create_observation(
    client: TestClient,
    ws: dict[str, Any],
    profile_id: str,
    *,
    property_name: str,
    numeric_value: float | None,
    canonical_unit: str | None,
    measurement_basis: str | None = "dry",
    raw_value: str | None = None,
    text_value: str | None = None,
) -> str:
    payload = {
        "material_profile_id": profile_id,
        "material_concept_id": str(ws["concept"].id),
        "property_definition_id": str(ws["definition"].id),
        "property_name": property_name,
        "raw_value": raw_value
        if raw_value is not None
        else (f"{numeric_value} {canonical_unit or ''}".strip() if numeric_value is not None else "not reported"),
        "numeric_value": numeric_value,
        "canonical_unit": canonical_unit,
        "measurement_basis": measurement_basis,
        "observation_status": "VERIFIED",
    }
    if text_value is not None:
        payload["text_value"] = text_value
    resp = client.post(
        f"/api/v1/material-intelligence/profiles/{profile_id}/observations",
        json=payload,
        headers=ws["headers"],
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _compare(
    client: TestClient,
    ws: dict[str, Any],
    obs_a: str,
    obs_b: str,
    **extra: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"obs_a_id": obs_a, "obs_b_id": obs_b}
    payload.update(extra)
    resp = client.post(
        "/api/v1/material-intelligence/observations/compare",
        json=payload,
        headers=ws["headers"],
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_directly_comparable(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Identical property, units and basis produce DIRECTLY_COMPARABLE."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=6.1,
        canonical_unit="percentage",
    )

    comparison = _compare(client, ws, obs_a, obs_b)
    assert comparison["result"] == ComparabilityResult.DIRECTLY_COMPARABLE.name
    assert comparison["property_a"] == "Moisture Content"
    assert comparison["property_b"] == "Moisture Content"
    assert comparison["unit_a"] == "percentage"
    assert comparison["unit_b"] == "percentage"
    assert comparison["dimension_compat"] == "IDENTICAL"
    assert comparison["conversion_factor"] == 1.0
    assert comparison["conditions_match"] is True
    assert comparison["reason"]
    assert comparison["notes"]


def test_comparable_after_conversion(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Convertible units produce COMPARABLE_AFTER_CONVERSION with a factor."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=52.0,
        canonical_unit="g/kg",
    )

    comparison = _compare(client, ws, obs_a, obs_b)
    assert (
        comparison["result"]
        == ComparabilityResult.COMPARABLE_AFTER_CONVERSION.name
    )
    assert comparison["dimension_compat"] == "CONVERTIBLE"
    assert comparison["conversion_factor"] == 10.0
    assert comparison["conditions_match"] is True


def test_not_comparable_different_properties(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Observations of different properties are NOT_COMPARABLE."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Density",
        numeric_value=2.5,
        canonical_unit="g/cm3",
    )

    comparison = _compare(client, ws, obs_a, obs_b)
    assert comparison["result"] == ComparabilityResult.NOT_COMPARABLE.name
    assert comparison["dimension_compat"] == "INCOMPATIBLE"
    assert "Different properties" in comparison["reason"]


def test_not_comparable_incompatible_dimensions(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Incompatible units for the same property are NOT_COMPARABLE."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=3.0,
        canonical_unit="meters",
    )

    comparison = _compare(client, ws, obs_a, obs_b)
    assert comparison["result"] == ComparabilityResult.NOT_COMPARABLE.name
    assert comparison["dimension_compat"] == "INCOMPATIBLE"
    assert "Incompatible dimensions" in comparison["reason"]


def test_insufficient_information(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Missing numeric values yield INSUFFICIENT_INFORMATION."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=None,
        canonical_unit="percentage",
        raw_value="not reported",
        text_value="not reported",
    )

    comparison = _compare(client, ws, obs_a, obs_b)
    assert (
        comparison["result"]
        == ComparabilityResult.INSUFFICIENT_INFORMATION.name
    )
    assert "lacks numeric values" in comparison["reason"]


def test_conditionally_comparable_different_bases(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Different measurement bases yield CONDITIONALLY_COMPARABLE."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
        measurement_basis="dry",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=6.0,
        canonical_unit="percentage",
        measurement_basis="wet",
    )

    comparison = _compare(client, ws, obs_a, obs_b)
    assert (
        comparison["result"] == ComparabilityResult.CONDITIONALLY_COMPARABLE.name
    )
    assert comparison["conditions_match"] is False
    assert "different measurement bases" in comparison["reason"]


def test_comparison_context_customisation(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Context flags control basis, conversion and legacy ID field support."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    dry_obs = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
        measurement_basis="dry",
    )
    wet_obs = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=6.0,
        canonical_unit="percentage",
        measurement_basis="wet",
    )

    # Allowing different conditions & not requiring same basis yields direct comparability.
    relaxed = _compare(
        client,
        ws,
        dry_obs,
        wet_obs,
        require_same_basis=False,
        allow_different_conditions=True,
    )
    assert relaxed["result"] in {r.name for r in ComparabilityResult}
    assert relaxed["result"] == ComparabilityResult.DIRECTLY_COMPARABLE.name
    assert relaxed["conditions_match"] is True

    # Legacy alias fields observation_id_a/b are supported.
    legacy = _compare(
        client,
        ws,
        dry_obs,
        dry_obs,
        observation_id_a=dry_obs,
        observation_id_b=dry_obs,
    )
    assert legacy["result"] == ComparabilityResult.DIRECTLY_COMPARABLE.name
    assert legacy["obs_a_id"] == dry_obs


def test_compare_disallowing_unit_conversion(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Convertible units become NOT_COMPARABLE when conversion is disallowed."""
    ws = material_workspace()
    profile_id = _create_profile(client, ws)
    obs_a = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=5.2,
        canonical_unit="percentage",
    )
    obs_b = _create_observation(
        client,
        ws,
        profile_id,
        property_name="Moisture Content",
        numeric_value=52.0,
        canonical_unit="g/kg",
    )

    comparison = _compare(
        client, ws, obs_a, obs_b, allow_unit_conversion=False
    )
    assert comparison["result"] == ComparabilityResult.NOT_COMPARABLE.name
    assert "unit conversion is not allowed" in comparison["reason"]


def test_compare_cross_tenant_and_missing(
    client: TestClient,
    material_workspace: Callable[..., dict[str, Any]],
) -> None:
    """Comparison enforces organisation isolation and missing IDs."""
    ws_a = material_workspace(email="cmp_iso_a@example.com")
    ws_b = material_workspace(email="cmp_iso_iso_b@example.com")
    profile_id = _create_profile(client, ws_a)
    obs_a = _create_observation(
        client,
        ws_a,
        profile_id,
        property_name="Density",
        numeric_value=2.5,
        canonical_unit="g/cm3",
    )
    obs_b = _create_observation(
        client,
        ws_a,
        profile_id,
        property_name="Density",
        numeric_value=2.6,
        canonical_unit="g/cm3",
    )

    cross = client.post(
        "/api/v1/material-intelligence/observations/compare",
        json={"obs_a_id": obs_a, "obs_b_id": obs_b},
        headers=ws_b["headers"],
    )
    assert cross.status_code == 403

    missing = client.post(
        "/api/v1/material-intelligence/observations/compare",
        json={"obs_a_id": str(uuid4()), "obs_b_id": obs_b},
        headers=ws_a["headers"],
    )
    assert missing.status_code == 404

    no_ids = client.post(
        "/api/v1/material-intelligence/observations/compare",
        json={},
        headers=ws_a["headers"],
    )
    assert no_ids.status_code == 422


def test_dimension_compatibility_identical() -> None:
    """Same units for a known property are IDENTICAL."""
    result = _check_dimension_compatibility(
        "moisture_content", "percentage", "percentage"
    )
    assert result == DimensionCompatibility.IDENTICAL


def test_dimension_compatibility_convertible() -> None:
    """Known convertible units are CONVERTIBLE."""
    result = _check_dimension_compatibility(
        "moisture_content", "percentage", "g/kg"
    )
    assert result == DimensionCompatibility.CONVERTIBLE


def test_dimension_compatibility_incompatible() -> None:
    """Different unit families for the same property are INCOMPATIBLE."""
    result = _check_dimension_compatibility(
        "moisture_content", "percentage", "meters"
    )
    assert result == DimensionCompatibility.INCOMPATIBLE


def test_dimension_compatibility_density_units() -> None:
    """Density units convert across g/cm3, kg/m3 and g/mL."""
    assert (
        _check_dimension_compatibility("density", "g/cm3", "kg/m3")
        == DimensionCompatibility.CONVERTIBLE
    )
    assert (
        _check_dimension_compatibility("density", "g/cm3", "meters")
        == DimensionCompatibility.INCOMPATIBLE
    )


def test_unit_compatibility_identical() -> None:
    """`_check_unit_compatibility` returns True for identical units."""
    result = _check_unit_compatibility(
        "percentage", "percentage", DimensionCompatibility.IDENTICAL
    )
    assert result is True


def test_unit_compatibility_convertible() -> None:
    """`_check_unit_compatibility` returns True for convertible units."""
    result = _check_unit_compatibility(
        "percentage", "g/kg", DimensionCompatibility.CONVERTIBLE
    )
    assert result is True


def test_unit_compatibility_incompatible() -> None:
    """`_check_unit_compatibility` returns False for incompatible dimensions."""
    result = _check_unit_compatibility(
        "percentage", "meters", DimensionCompatibility.INCOMPATIBLE
    )
    assert result is False


def test_conversion_factor_known() -> None:
    """Known conversion factors are exact."""
    assert _get_conversion_factor("percentage", "g/kg") == 10.0
    assert _get_conversion_factor("g/kg", "percentage") == 0.1
    assert _get_conversion_factor("percentage", "percentage") == 1.0
    assert _get_conversion_factor("g/cm3", "kg/m3") == 1000.0
    assert _get_conversion_factor("kg/m3", "g/cm3") == 0.001


def test_conversion_factor_unknown() -> None:
    """Unknown unit pairs return None."""
    assert _get_conversion_factor("percentage", "meters") is None
    assert _get_conversion_factor("percentage", None) is None
    assert _get_conversion_factor(None, None) == 1.0


def test_assess_comparability_with_dicts_and_context() -> None:
    """The engine is deterministic and works with plain dict observations."""
    a = {
        "property_name": "Density",
        "canonical_unit": "g/cm3",
        "numeric_value": 2.5,
        "measurement_basis": "dry",
    }
    b = {
        "property_name": "Density",
        "canonical_unit": "kg/m3",
        "numeric_value": 2500.0,
        "measurement_basis": "dry",
    }
    result = assess_comparability(a, b, ComparisonContext())
    assert result.result is ComparabilityResult.COMPARABLE_AFTER_CONVERSION
    assert result.conversion_factor == 1000.0
    assert result.dimension_compat == DimensionCompatibility.CONVERTIBLE

    blocked = assess_comparability(
        a, b, ComparisonContext(allow_unit_conversion=False)
    )
    assert blocked.result is ComparabilityResult.NOT_COMPARABLE

    c = {"property_name": "Density", "canonical_unit": "g/cm3", "numeric_value": 2.5}
    d = {
        "property_name": "Density",
        "canonical_unit": "g/cm3",
        "numeric_value": 2.6,
        "measurement_basis": "wet",
    }
    conditional = assess_comparability(c, d)
    assert conditional.result is ComparabilityResult.CONDITIONALLY_COMPARABLE
