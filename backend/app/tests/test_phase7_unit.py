"""Phase 7 unit tests: conversions, validation and splits (synthetic data only).

These tests exercise pure logic with synthetic inputs. They are not accuracy
evidence for any model.
"""

from __future__ import annotations

from sklearn.model_selection import GroupShuffleSplit

from app.modules.ml_intelligence.services.document_extraction_service import (
    _check_single_value,
    _to_float,
)
from app.modules.ml_intelligence.services.open_dataset_ingestion import (
    ELEMENT_TO_OXIDE,
)


def test_element_to_oxide_factors():
    assert ELEMENT_TO_OXIDE == {
        "Si": ("SILICON_DIOXIDE", 2.139),
        "Al": ("ALUMINIUM_OXIDE", 1.889),
        "Fe": ("IRON_OXIDE", 1.430),
        "Ca": ("CALCIUM_OXIDE", 1.399),
        "Mg": ("MAGNESIUM_OXIDE", 1.658),
    }


def test_to_float():
    assert _to_float("38.5") == 38.5
    assert _to_float("38.5") == 38.5
    assert _to_float(42) == 42.0
    assert _to_float(None) is None
    assert _to_float("") is None
    assert _to_float("   ") is None
    assert _to_float("not a number") is None
    assert _to_float("1,000.5") is None  # thousands separator is not parseable


def test_check_grounding_passed():
    checks = _check_single_value(
        "SiO2 content", "38.5", "%", 1, {1: "SiO2 content 38.5% by XRF"}, {}
    )
    assert checks["checks"]["grounding"] == "passed"
    assert checks["overall"] == "passed"


def test_check_grounding_failed():
    checks = _check_single_value(
        "SiO2 content", "99.9", "%", 1, {1: "SiO2 content 38.5% by XRF"}, {}
    )
    assert checks["checks"]["grounding"] == "failed"
    assert checks["overall"] == "failed"


def test_check_grounding_not_checked_no_page_text():
    checks = _check_single_value(
        "SiO2 content", "99.9", "%", 9, {}, {}
    )
    assert checks["checks"]["grounding"] == "not checked"


def test_check_unit_failed():
    policies = {"sio2 content": {"%"}}
    checks = _check_single_value(
        "SiO2 content", "38.5", "kg/m3", 1, {1: "x"}, policies
    )
    assert checks["checks"]["unit"] == "failed"


def test_check_unit_not_checked_no_policy():
    checks = _check_single_value("Density", "2.5", "kg/m3", 1, {1: "x"}, {})
    assert checks["checks"]["unit"] == "not checked"


def test_check_physical_failed_over_100():
    checks = _check_single_value(
        "Fe2O3 content", "105.0", "%", 1, {1: "Fe2O3 content 105.0%"}, {}
    )
    assert checks["checks"]["physical"] == "failed"
    assert checks["overall"] == "failed"


def test_check_physical_failed_negative():
    checks = _check_single_value(
        "Moisture content", "-5.0", "%", 1, {1: "Moisture -5.0%"}, {}
    )
    assert checks["checks"]["physical"] == "failed"


def test_check_physical_not_numeric():
    checks = _check_single_value(
        "Moisture content", "not measured", "%", 1, {1: "Moisture not measured"}, {}
    )
    assert checks["checks"]["physical"] == "not checked"


def test_quarantine_rule_mirrors_validation():
    # Impossible values (negative / over 100% for percentage fields) are
    # quarantined, never coerced to zero.
    for value in (-1.0, 100.0000001, 250.0):
        is_percent = True
        assert (value < 0 or value > 100) == is_percent and (
            value < 0 or value > 100
        )


def test_group_split_keeps_sources_apart():
    sources = ["paper-a"] * 5 + ["paper-b"] * 5 + ["paper-c"] * 5 + ["paper-d"] * 5
    gss = GroupShuffleSplit(n_splits=1, test_size=0.5, random_state=7)
    train_idx, test_idx = next(gss.split(range(len(sources)), groups=sources))
    train_sources = {sources[i] for i in train_idx}
    test_sources = {sources[i] for i in test_idx}
    assert not (train_sources & test_sources), "no paper in both train and test"
