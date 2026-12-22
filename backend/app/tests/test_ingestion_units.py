from app.modules.ingestion.extraction.unit_parser import (
    convert_to_base,
    is_convertible_dimension,
    list_supported_units,
    normalise_unit,
    parse_measurement,
    parse_value,
)


def test_parse_value_numeric() -> None:
    assert parse_value("55.8") == 55.8
    assert parse_value("-3.2") == -3.2
    assert parse_value("1.5e2") == 150.0
    assert parse_value("not a number") is None


def test_normalise_unit() -> None:
    assert normalise_unit("%") == "%"
    assert normalise_unit("wt%") == "wt%"
    assert normalise_unit("mg/l") == "mgl"
    assert normalise_unit("kg/m³") == "kg/m3"
    assert normalise_unit("metric tonne") == "tonne"
    assert normalise_unit("unknown unit") is None
    assert normalise_unit(None) is None


def test_parse_measurement_percent() -> None:
    result = parse_measurement("55.8", "%")
    assert result.numeric_value == 55.8
    assert result.canonical_unit == "%"
    assert result.category == "concentration"
    assert result.normalised_value == 55.8
    assert result.ambiguous is False


def test_convert_to_base() -> None:
    assert convert_to_base(1.0, "kg") == 1000.0
    assert convert_to_base(1.0, "tonne") == 1_000_000.0
    assert convert_to_base(1000.0, "mg") == 1.0
    assert convert_to_base(1.0, "unknown") is None


def test_is_convertible_dimension() -> None:
    assert is_convertible_dimension("kg", "g") is True
    assert is_convertible_dimension("kg", "l") is False
    assert is_convertible_dimension("unknown", "kg") is False


def test_list_supported_units_non_empty() -> None:
    units = list_supported_units()
    assert "%" in units
    assert "kg" in units
    assert "°c" in units


def test_ambiguous_measurement() -> None:
    result = parse_measurement("abc", "%")
    assert result.numeric_value is None
    assert result.ambiguous is True
