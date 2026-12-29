from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from app.modules.ingestion.extraction.text_normalizer import normalise_chemical_name
from app.modules.ingestion.extraction.unit_parser import parse_measurement

logger = logging.getLogger("circuit.ingestion.extraction.semantic_extractor")

_MATERIAL_CANDIDATES = [
    "fly ash",
    "bottom ash",
    "blast furnace slag",
    "ground granulated blast furnace slag",
    "ggbs",
    "processed steel slag",
    "steel slag aggregates",
    "steel slag",
    "bof slag",
    "eaf slag",
    "ladle slag",
    "red mud",
    "silica fume",
    "foundry sand",
    "phosphogypsum",
    "bagasse ash",
    "rice husk ash",
    "industrial wastewater",
    "waste heat",
    "recovered solvents",
    "clinker",
    "gypsum",
    "lime",
    "cement kiln dust",
    "portland cement",
    "slag cement",
]

_QUANTITY_KEYWORDS = [
    "quantity",
    "available",
    "production",
    "daily",
    "monthly",
    "annual",
    "storage capacity",
    "consumption",
    "batch",
    "tonnes",
    "tons",
    "kg",
    "output",
    "yield",
]

_PROCESS_KEYWORDS = [
    "temperature",
    "pressure",
    "duration",
    "moisture",
    "particle size",
    "heating",
    "drying",
    "grinding",
    "separation",
    "treatment",
]

_CANONICAL_PROPERTIES = {
    "sio2": "silicon_dioxide",
    "al2o3": "aluminium_oxide",
    "fe2o3": "iron_oxide",
    "feo": "ferrous_oxide",
    "cao": "calcium_oxide",
    "mgo": "magnesium_oxide",
    "na2o": "sodium_oxide",
    "k2o": "potassium_oxide",
    "so3": "sulfur_trioxide",
    "tio2": "titanium_dioxide",
    "loi": "loss_on_ignition",
    "moisture": "moisture",
    "ph": "ph",
    "density": "density",
    "bulk density": "bulk_density",
    "specific gravity": "specific_gravity",
    "particle size": "particle_size",
    "contact angle": "contact_angle",
    "water absorption": "water_absorption",
    "compressive strength": "compressive_strength",
    "blaine fineness": "blaine_fineness",
    "free lime": "free_lime",
    "free mgo": "free_mgo",
    "basicity": "basicity",
    "porosity": "porosity",
    "soundness": "soundness",
}


@dataclass
class MaterialCandidate:
    name: str
    canonical_name: str | None
    category_candidate: str | None
    source_text: str
    page_number: int | None
    confidence: float


@dataclass
class ExtractedMeasurement:
    property_name: str
    canonical_property: str | None
    raw_value: str
    numeric_value: float | None
    raw_unit: str | None
    canonical_unit: str | None
    normalised_value: float | None
    measurement_basis: str | None
    source_text: str
    page_number: int | None
    table_identifier: str | None
    confidence: float


@dataclass
class SemanticExtractionResult:
    materials: list[MaterialCandidate] = field(default_factory=list)
    measurements: list[ExtractedMeasurement] = field(default_factory=list)
    quantity_mentions: list[dict[str, Any]] = field(default_factory=list)
    process_mentions: list[dict[str, Any]] = field(default_factory=list)


class SemanticExtractor:
    """Deterministic-first semantic extraction of industrial material information.

    Outputs are candidates only; they are not treated as scientifically verified
    facts until corroborated by evidence and domain review.
    """

    def __init__(self) -> None:
        self._material_pattern = re.compile(
            "|".join(re.escape(m) for m in _MATERIAL_CANDIDATES), re.IGNORECASE
        )

    def extract(
        self, full_text: str, pages: list[dict[str, Any]], tables: list[dict[str, Any]]
    ) -> SemanticExtractionResult:
        result = SemanticExtractionResult()
        result.materials = self._extract_materials(full_text, pages)
        result.measurements = self._extract_measurements(full_text, pages, tables)
        result.quantity_mentions = self._extract_quantity_mentions(full_text, pages)
        result.process_mentions = self._extract_process_mentions(full_text, pages)
        return result

    def _page_for_text(self, text: str, pages: list[dict[str, Any]]) -> int | None:
        normalised_target = normalise_chemical_name(text).lower()
        for page in pages:
            page_text = normalise_chemical_name(page.get("text", "")).lower()
            if normalised_target in page_text:
                return page.get("page_number")
        return None

    def _extract_materials(
        self, full_text: str, pages: list[dict[str, Any]]
    ) -> list[MaterialCandidate]:
        materials: list[MaterialCandidate] = []
        seen: set[str] = set()
        for match in self._material_pattern.finditer(full_text):
            name = match.group(0)
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            canonical = normalise_chemical_name(name)
            materials.append(
                MaterialCandidate(
                    name=name,
                    canonical_name=canonical,
                    category_candidate="industrial_byproduct",
                    source_text=name,
                    page_number=self._page_for_text(name, pages),
                    confidence=0.8,
                )
            )
        return materials

    def _extract_measurements(
        self,
        full_text: str,
        pages: list[dict[str, Any]],
        tables: list[dict[str, Any]],
    ) -> list[ExtractedMeasurement]:
        measurements: list[ExtractedMeasurement] = []

        # Table-based measurements.
        for table in tables:
            table_id = table.get("table_id", "unknown")
            page_number = table.get("page_number")
            for row in table.get("rows", []):
                for header, value in row.items():
                    parsed = parse_measurement(value, header)
                    if parsed.numeric_value is None:
                        continue
                    measurements.append(
                        ExtractedMeasurement(
                            property_name=header,
                            canonical_property=_CANONICAL_PROPERTIES.get(
                                header.strip().lower()
                            ),
                            raw_value=value,
                            numeric_value=parsed.numeric_value,
                            raw_unit=parsed.raw_unit,
                            canonical_unit=parsed.canonical_unit,
                            normalised_value=parsed.normalised_value,
                            measurement_basis=parsed.category,
                            source_text=f"{header}={value}",
                            page_number=page_number,
                            table_identifier=table_id,
                            confidence=0.75 if not parsed.ambiguous else 0.5,
                        )
                    )

        # Text-based measurements: number + unit pairs.
        for candidate in self._find_measurement_candidates(full_text):
            parsed = parse_measurement(candidate["value"], candidate["unit"])
            if parsed.numeric_value is None:
                continue
            measurements.append(
                ExtractedMeasurement(
                    property_name=candidate["property"] or "measurement",
                    canonical_property=_CANONICAL_PROPERTIES.get(
                        (candidate["property"] or "").strip().lower()
                    ),
                    raw_value=candidate["value"],
                    numeric_value=parsed.numeric_value,
                    raw_unit=candidate["unit"],
                    canonical_unit=parsed.canonical_unit,
                    normalised_value=parsed.normalised_value,
                    measurement_basis=parsed.category,
                    source_text=candidate["source"],
                    page_number=self._page_for_text(candidate["source"], pages),
                    table_identifier=None,
                    confidence=0.6 if not parsed.ambiguous else 0.4,
                )
            )

        return measurements

    def _find_measurement_candidates(self, text: str) -> list[dict[str, str]]:
        pattern = re.compile(
            r"([A-Za-z][A-Za-z²₃μ°/%\s]{0,40}?)\s*[:]?\s*"
            r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*"
            r"([A-Za-z%°/μ]{1,16})"
        )
        candidates: list[dict[str, str]] = []
        for match in pattern.finditer(text):
            candidates.append(
                {
                    "property": match.group(1).strip(),
                    "value": match.group(2),
                    "unit": match.group(3).strip(),
                    "source": match.group(0).strip(),
                }
            )
        return candidates

    def _extract_quantity_mentions(
        self, full_text: str, pages: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        mentions: list[dict[str, Any]] = []
        lower = full_text.lower()
        for keyword in _QUANTITY_KEYWORDS:
            if keyword in lower:
                mentions.append(
                    {
                        "keyword": keyword,
                        "page_number": self._page_for_text(keyword, pages),
                        "source_text": keyword,
                    }
                )
        return mentions

    def _extract_process_mentions(
        self, full_text: str, pages: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        mentions: list[dict[str, Any]] = []
        lower = full_text.lower()
        for keyword in _PROCESS_KEYWORDS:
            if keyword in lower:
                mentions.append(
                    {
                        "keyword": keyword,
                        "page_number": self._page_for_text(keyword, pages),
                        "source_text": keyword,
                    }
                )
        return mentions

    def supported_materials(self) -> list[str]:
        return list(_MATERIAL_CANDIDATES)

    def supported_properties(self) -> dict[str, str]:
        return dict(_CANONICAL_PROPERTIES)
