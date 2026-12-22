from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger("circuit.ingestion.extraction.text_normalizer")

_WHITESPACE_COLLAPSE = re.compile(r"\s+")
_SUBSCRIPT_MAP = str.maketrans(
    {
        "₀": "0",
        "₁": "1",
        "₂": "2",
        "₃": "3",
        "₄": "4",
        "₅": "5",
        "₆": "6",
        "₇": "7",
        "₈": "8",
        "₉": "9",
    }
)

_CHEMICAL_NORMALISATIONS = {
    "sio2": "SiO2",
    "sio₂": "SiO2",
    "al2o3": "Al2O3",
    "al2o₃": "Al2O3",
    "fe2o3": "Fe2O3",
    "fe2o₃": "Fe2O3",
    "cao": "CaO",
    "mgo": "MgO",
    "na2o": "Na2O",
    "na2o₂": "Na2O2",
    "k2o": "K2O",
    "k2o₂": "K2O2",
    "so3": "SO3",
    "tio2": "TiO2",
    "tio₂": "TiO2",
    "loi": "LOI",
}


@dataclass
class NormalisedText:
    original: str
    normalised: str
    operations: list[str]


def normalise_whitespace(text: str) -> str:
    return _WHITESPACE_COLLAPSE.sub(" ", text).strip()


def normalise_subscripts(text: str) -> str:
    return text.translate(_SUBSCRIPT_MAP)


def normalise_chemical_name(name: str) -> str:
    key = name.strip().lower()
    return _CHEMICAL_NORMALISATIONS.get(key, name.strip())


def normalise_text(text: str) -> NormalisedText:
    original = text
    operations: list[str] = []
    result = text
    result = normalise_whitespace(result)
    operations.append("whitespace_collapse")
    result = normalise_subscripts(result)
    if result != text:
        operations.append("subscript_normalisation")
    result = normalise_chemical_name(result)
    if result != text.strip():
        operations.append("chemical_name_normalisation")
    return NormalisedText(original=original, normalised=result, operations=operations)


def extract_measurement_candidates(text: str) -> list[str]:
    """Return substrings that look like a number followed by an optional unit."""
    pattern = re.compile(
        r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([A-Za-z%°/²³μμ]*[A-Za-z%°μ]*)"
    )
    return [match.group(0).strip() for match in pattern.finditer(text)]


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [part.strip() for part in parts if part.strip()]
