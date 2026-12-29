"""Statistical range checks (Phase 4).

Median and median absolute deviation per material and property, computed
exclusively from reviewed, non-superseded observations in the public
reference datasets.  With fewer than 8 samples the range is reported as
"not enough data".  The range always comes from literature - never from a
model - and the sample count is disclosed with every result.
"""

from __future__ import annotations

from statistics import median
from typing import Any
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.material_concept import MaterialConcept
from app.models.property_definition import PropertyDefinition
from app.models.material_property_observation import MaterialPropertyObservation

MIN_SAMPLES = 8


class RangeCheckService:
    """Literature-based statistical range checks."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def range_check(
        self,
        material_concept_id: UUID,
        property_code: str,
    ) -> dict[str, Any]:
        """Return the median/MAD range for a material and property.

        ``basis`` is always "literature": the range is computed from the
        registered open literature datasets, not from a model.
        """
        concept = self._session.get(MaterialConcept, material_concept_id)
        if concept is None:
            raise NotFoundError(
                "material_concept_not_found", "Material concept not found."
            )
        definition = self._session.scalar(
            select(PropertyDefinition).where(
                PropertyDefinition.property_code == property_code
            )
        )
        if definition is None:
            raise NotFoundError(
                "property_definition_not_found", "Property definition not found."
            )

        values: list[float] = []
        for obs in self._session.scalars(
            select(MaterialPropertyObservation).where(
                MaterialPropertyObservation.material_concept_id == material_concept_id,
                MaterialPropertyObservation.property_definition_id == definition.id,
                MaterialPropertyObservation.is_superseded.is_(False),
                MaterialPropertyObservation.observation_status == "VERIFIED",
            )
        ):
            value = obs.normalised_value if obs.normalised_value is not None else obs.numeric_value
            if value is not None:
                values.append(float(value))

        sample_count = len(values)
        if sample_count < MIN_SAMPLES:
            return {
                "material_concept_id": str(material_concept_id),
                "material_name": concept.preferred_name,
                "property_code": property_code,
                "property_name": definition.preferred_name,
                "unit": definition.canonical_unit,
                "sample_count": sample_count,
                "range": None,
                "median": None,
                "mad": None,
                "basis": "literature",
                "status": "not_enough_data",
                "message": (
                    f"not enough data: {sample_count} verified observations "
                    f"(need {MIN_SAMPLES})"
                ),
            }

        values.sort()
        med = median(values)
        mad = median([abs(v - med) for v in values])
        return {
            "material_concept_id": str(material_concept_id),
            "material_name": concept.preferred_name,
            "property_code": property_code,
            "property_name": definition.preferred_name,
            "unit": definition.canonical_unit,
            "sample_count": sample_count,
            "median": med,
            "mad": mad,
            "range_lower": med - mad,
            "range_upper": med + mad,
            "basis": "literature",
            "status": "ok",
            "message": (
                f"range from {sample_count} verified literature observations "
                f"(median/MAD; not a model prediction)"
            ),
        }
