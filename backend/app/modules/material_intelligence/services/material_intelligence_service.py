"""Main service for material intelligence operations.

Provides high-level operations for material profiles, property observations,
measurement conditions, and comparability assessments.
"""

from __future__ import annotations

import math
import uuid
from collections import Counter, defaultdict
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.measurement_condition import MeasurementCondition
from app.models.observation_version import ObservationVersion
from app.modules.material_intelligence.repositories.material_profile_repository import (
    MaterialProfileRepository,
)
from app.modules.material_intelligence.repositories.material_property_observation_repository import (
    MaterialPropertyObservationRepository,
)
from app.modules.material_intelligence.repositories.observation_version_repository import (
    ObservationVersionRepository,
)
from app.modules.material_intelligence.services.property_comparability import (
    ComparisonContext,
    DimensionCompatibility,
    _check_dimension_compatibility,
    _get_conversion_factor,
    _normalise_unit,
    assess_comparability,
)


class MaterialIntelligenceService:
    """Main service for material intelligence operations."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._profile_repo = MaterialProfileRepository(session)
        self._observation_repo = MaterialPropertyObservationRepository(session)
        self._version_repo = ObservationVersionRepository(session)

    # ---- Material Profile Operations ----

    def create_profile(
        self,
        *,
        material_concept_id: uuid.UUID,
        profile_type: str,
        profile_name: str,
        description: str | None = None,
        geographic_scope: str | None = None,
        industrial_sector: str | None = None,
        facility_reference: str | None = None,
        source_classification: str | None = None,
        organisation_id: uuid.UUID | None = None,
        profile_status: str = "ACTIVE",
        created_by: uuid.UUID | None = None,
    ) -> MaterialProfile:
        """Create a new material profile."""
        now = datetime.now(UTC)
        profile = MaterialProfile(
            material_concept_id=material_concept_id,
            profile_type=profile_type,
            profile_name=profile_name,
            description=description,
            geographic_scope=geographic_scope,
            industrial_sector=industrial_sector,
            facility_reference=facility_reference,
            source_classification=source_classification,
            organisation_id=organisation_id,
            profile_status=profile_status,
            created_at=now,
            updated_at=now,
        )
        profile = self._profile_repo.create(profile)
        self._session.commit()
        return profile

    def get_profile(self, profile_id: uuid.UUID) -> MaterialProfile | None:
        """Get a material profile by ID."""
        return self._profile_repo.get_by_id(profile_id)

    def get_profiles_by_organisation(
        self, organisation_id: uuid.UUID
    ) -> list[MaterialProfile]:
        """Get all profiles for an organisation."""
        return self._profile_repo.get_by_organisation(organisation_id)

    def get_global_references(
        self, organisation_id: uuid.UUID | None = None
    ) -> list[MaterialProfile]:
        """Get global reference profiles."""
        return self._profile_repo.get_global_references(organisation_id)

    def list_profiles(
        self,
        *,
        organisation_id: uuid.UUID,
        profile_type: str | None = None,
        material_concept_id: uuid.UUID | None = None,
        filter_organisation_id: uuid.UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[MaterialProfile], int, dict[uuid.UUID, int]]:
        """List profiles visible to an organisation with filters and pagination.

        Returns (profiles, total, observation_counts).
        """
        stmt = select(MaterialProfile)
        if profile_type == "GLOBAL_REFERENCE":
            stmt = stmt.where(MaterialProfile.profile_type == "GLOBAL_REFERENCE")
        elif profile_type:
            stmt = stmt.where(
                MaterialProfile.organisation_id == organisation_id,
                MaterialProfile.profile_type == profile_type,
            )
        else:
            stmt = stmt.where(
                or_(
                    MaterialProfile.organisation_id == organisation_id,
                    MaterialProfile.profile_type == "GLOBAL_REFERENCE",
                )
            )

        if filter_organisation_id is not None:
            if filter_organisation_id != organisation_id:
                return [], 0, {}
            stmt = stmt.where(MaterialProfile.organisation_id == filter_organisation_id)

        if material_concept_id is not None:
            stmt = stmt.where(
                MaterialProfile.material_concept_id == material_concept_id
            )

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = int(self._session.scalar(count_stmt) or 0)

        page = max(1, page)
        page_size = max(1, min(page_size, 200))
        stmt = (
            stmt.order_by(MaterialProfile.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        profiles = list(self._session.scalars(stmt).all())

        counts: dict[uuid.UUID, int] = {}
        if profiles:
            ids = [p.id for p in profiles]
            rows = self._session.execute(
                select(
                    MaterialPropertyObservation.material_profile_id,
                    func.count(MaterialPropertyObservation.id),
                )
                .where(MaterialPropertyObservation.material_profile_id.in_(ids))
                .group_by(MaterialPropertyObservation.material_profile_id)
            ).all()
            counts = {row[0]: int(row[1]) for row in rows}

        return profiles, total, counts

    def get_observation_count(self, profile_id: uuid.UUID) -> int:
        """Count observations belonging to a profile."""
        return int(
            self._session.scalar(
                select(func.count(MaterialPropertyObservation.id)).where(
                    MaterialPropertyObservation.material_profile_id == profile_id
                )
            )
            or 0
        )

    def update_profile(
        self, profile: MaterialProfile, **kwargs: Any
    ) -> MaterialProfile:
        """Update a material profile."""
        for key, value in kwargs.items():
            if hasattr(profile, key):
                setattr(profile, key, value)
        profile.updated_at = datetime.now(UTC)
        profile = self._profile_repo.update(profile)
        self._session.commit()
        return profile

    # ---- Material Property Observation Operations ----

    def create_observation(
        self,
        *,
        material_profile_id: uuid.UUID,
        material_concept_id: uuid.UUID,
        property_definition_id: uuid.UUID,
        property_name: str,
        raw_value: str,
        canonical_property: str | None = None,
        numeric_value: float | None = None,
        text_value: str | None = None,
        boolean_value: bool | None = None,
        raw_unit: str | None = None,
        canonical_unit: str | None = None,
        normalised_value: float | None = None,
        measurement_basis: str | None = None,
        measurement_method: str | None = None,
        test_standard: str | None = None,
        sample_identifier: str | None = None,
        sample_date: datetime | None = None,
        measurement_date: datetime | None = None,
        observed_at: datetime | None = None,
        source_type: str | None = None,
        evidence_record_id: uuid.UUID | None = None,
        extraction_version_id: uuid.UUID | None = None,
        organisation_id: uuid.UUID | None = None,
        facility_reference: str | None = None,
        observation_status: str = "UNVERIFIED",
        confidence_score: float | None = None,
        measurement_condition_id: uuid.UUID | None = None,
    ) -> MaterialPropertyObservation:
        """Create a new material property observation."""
        if organisation_id is None:
            raise ValueError("organisation_id is required")
        observed_at = observed_at or datetime.now(UTC)

        observation = MaterialPropertyObservation(
            material_profile_id=material_profile_id,
            material_concept_id=material_concept_id,
            property_definition_id=property_definition_id,
            property_name=property_name,
            canonical_property=canonical_property,
            raw_value=raw_value,
            numeric_value=numeric_value,
            text_value=text_value,
            boolean_value=boolean_value,
            raw_unit=raw_unit,
            canonical_unit=canonical_unit,
            normalised_value=normalised_value,
            measurement_basis=measurement_basis,
            measurement_method=measurement_method,
            test_standard=test_standard,
            sample_identifier=sample_identifier,
            sample_date=sample_date,
            measurement_date=measurement_date,
            observed_at=observed_at,
            source_type=source_type,
            evidence_record_id=evidence_record_id,
            extraction_version_id=extraction_version_id,
            organisation_id=organisation_id,
            facility_reference=facility_reference,
            observation_status=observation_status,
            confidence_score=confidence_score,
            measurement_condition_id=measurement_condition_id,
            is_superseded=False,
            superseded_by_version_id=None,
        )
        observation = self._observation_repo.create(observation)
        self._session.commit()
        return observation

    def get_observation(
        self, observation_id: uuid.UUID
    ) -> MaterialPropertyObservation | None:
        """Get an observation by ID."""
        return self._observation_repo.get_by_id(observation_id)

    def get_observations_by_profile(
        self, profile_id: uuid.UUID
    ) -> list[MaterialPropertyObservation]:
        """Get all observations for a profile."""
        return self._observation_repo.get_by_profile(profile_id)

    def get_observations_by_profile_and_status(
        self, profile_id: uuid.UUID, status: str
    ) -> list[MaterialPropertyObservation]:
        """Get observations for a profile filtered by status."""
        return self._observation_repo.get_by_profile_and_status(profile_id, status)

    def get_recent_observations_by_profile(
        self, profile_id: uuid.UUID, limit: int = 50
    ) -> list[MaterialPropertyObservation]:
        """Get recent observations for a profile."""
        return self._observation_repo.get_recent_by_profile(profile_id, limit)

    def count_pending_reviews(self, organisation_id: uuid.UUID) -> int:
        """Count observations awaiting review (UNVERIFIED or PENDING_REVIEW)
        across all profiles in the organisation."""
        stmt = select(func.count(MaterialPropertyObservation.id)).where(
            MaterialPropertyObservation.organisation_id == organisation_id,
            MaterialPropertyObservation.observation_status.in_(
                ["UNVERIFIED", "PENDING_REVIEW"]
            ),
        )
        return int(self._session.scalar(stmt) or 0)

    def update_observation(
        self, observation: MaterialPropertyObservation, **kwargs: Any
    ) -> MaterialPropertyObservation:
        """Update a material property observation."""
        for key, value in kwargs.items():
            if hasattr(observation, key):
                setattr(observation, key, value)
        observation = self._observation_repo.update(observation)
        self._session.commit()
        return observation

    def create_observation_version(
        self,
        observation: MaterialPropertyObservation,
        *,
        correction_reason: str | None = None,
        corrected_by_user_id: uuid.UUID | None = None,
    ) -> ObservationVersion:
        """Create an immutable audit version snapshot of an observation."""
        latest_version = self._version_repo.get_latest(observation.id)
        next_version_number = (
            latest_version.version_number if latest_version else 0
        ) + 1

        version = ObservationVersion(
            observation_id=observation.id,
            version_number=next_version_number,
            raw_value=observation.raw_value,
            numeric_value=observation.numeric_value,
            raw_unit=observation.raw_unit,
            canonical_unit=observation.canonical_unit,
            measurement_basis=observation.measurement_basis,
            measurement_method=observation.measurement_method,
            test_standard=observation.test_standard,
            sample_identifier=observation.sample_identifier,
            sample_date=observation.sample_date,
            measurement_date=observation.measurement_date,
            observed_at=observation.observed_at,
            source_type=observation.source_type,
            evidence_id=observation.evidence_record_id,
            extraction_version_id=observation.extraction_version_id,
            organisation_id=observation.organisation_id,
            facility_reference=observation.facility_reference,
            review_status=observation.observation_status,
            confidence_score=observation.confidence_score,
            correction_reason=correction_reason,
            corrected_by_user_id=corrected_by_user_id,
            created_at=datetime.now(UTC),
        )
        return self._version_repo.create(version)

    def get_observation_versions(
        self, observation_id: uuid.UUID
    ) -> list[ObservationVersion]:
        """Get the audit trail of versions for an observation."""
        return self._version_repo.get_by_observation(observation_id)

    def supersede_observation(
        self,
        observation: MaterialPropertyObservation,
        *,
        correction_reason: str | None = None,
        corrected_by_user_id: uuid.UUID | None = None,
    ) -> tuple[MaterialPropertyObservation, ObservationVersion]:
        """Mark an observation as superseded and snapshot a new audit version.

        Historical state is preserved: the observation's raw values, status
        and provenance remain untouched, ``is_superseded`` is flipped and a
        new immutable ``ObservationVersion`` captures the state at the time of
        supersession.
        """
        version = self.create_observation_version(
            observation,
            correction_reason=correction_reason,
            corrected_by_user_id=corrected_by_user_id,
        )
        observation.is_superseded = True
        observation.superseded_by_version_id = version.id
        self._observation_repo.update(observation)
        self._session.commit()
        return observation, version

    def compare_observations(
        self,
        observation_id_a: uuid.UUID,
        observation_id_b: uuid.UUID,
        context: ComparisonContext | None = None,
    ) -> Any:
        """Compare two observations for comparability."""
        obs_a = self._observation_repo.get_by_id(observation_id_a)
        obs_b = self._observation_repo.get_by_id(observation_id_b)
        if obs_a is None or obs_b is None:
            raise ValueError("One or both observations not found")
        return assess_comparability(obs_a, obs_b, context)

    def get_statistics(
        self,
        profile_id: uuid.UUID,
        *,
        status: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        organisation_id: uuid.UUID | None = None,
        facility_reference: str | None = None,
        measurement_basis: str | None = None,
        property_definition_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Get variability statistics for a profile's observations.

        Only active numeric observations are eligible. Superseded observations are
        always excluded with explicit disclosure. Default status is ``VERIFIED``.
        The summary targets a single property and unit family (selecting the
        best-represented property when no explicit property filter is supplied)
        and never silently mixes incompatible properties, units, or measurement
        bases. Statistics below their documented minimum sample size are omitted
        and disclosed rather than fabricated.
        """
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == profile_id
        )
        all_observations = list(self._session.scalars(stmt).all())
        superseded_numeric = [
            obs
            for obs in all_observations
            if (obs.numeric_value is not None or obs.normalised_value is not None)
            and obs.is_superseded
        ]
        active_numeric = [
            obs
            for obs in all_observations
            if (obs.numeric_value is not None or obs.normalised_value is not None)
            and not obs.is_superseded
        ]

        def _tz(dt: datetime | None) -> datetime | None:
            if dt is not None and dt.tzinfo is None:
                return dt.replace(tzinfo=UTC)
            return dt

        status_filter = status or "VERIFIED"
        start_dt = _tz(start_date)
        end_dt = _tz(end_date)

        def _effective_date(obs: MaterialPropertyObservation) -> datetime | None:
            """Prefer measurement/sample date, falling back to observed_at."""
            return _tz(obs.measurement_date or obs.sample_date or obs.observed_at)

        def _empty_stats(
            *,
            property_name: str | None = None,
            target_unit: str | None = None,
            chosen_basis: str | None = None,
            reason_counts: dict[str, int] | None = None,
            excluded_count: int | None = None,
        ) -> dict[str, Any]:
            counts = dict(reason_counts or {})
            return {
                "property": property_name,
                "properties": [property_name] if property_name else [],
                "property_definition_id": (
                    str(property_definition_id) if property_definition_id else None
                ),
                "unit": target_unit,
                "units": [target_unit] if target_unit else [],
                "measurement_basis": (
                    chosen_basis if chosen_basis is not None else measurement_basis
                ),
                "count": 0,
                "observation_count": 0,
                "excluded_count": (
                    excluded_count
                    if excluded_count is not None
                    else sum(counts.values())
                ),
                "min": None,
                "max": None,
                "mean": None,
                "median": None,
                "std_dev": None,
                "iqr": None,
                "percentiles": {},
                "insufficient_statistics": [],
                "sample_exclusion_reason": "no_numeric_observations",
                "exclusion_reasons": ["no_numeric_observations"],
                "exclusion_breakdown": counts,
                "conversion_factors": [],
                "statistical_method": "descriptive_statistics_sample",
                "applicable_filters": {
                    "organisation": (str(organisation_id) if organisation_id else None),
                    "measurement_basis": measurement_basis,
                    "selected_measurement_basis": chosen_basis,
                    "property_definition_id": (
                        str(property_definition_id) if property_definition_id else None
                    ),
                    "status": status_filter,
                    "start_date": start_dt.isoformat() if start_dt else None,
                    "end_date": end_dt.isoformat() if end_dt else None,
                    "facility_reference": facility_reference,
                },
                "time_window": {
                    "start": start_dt.isoformat() if start_dt else None,
                    "end": end_dt.isoformat() if end_dt else None,
                },
            }

        def _ordered_reasons(counts: dict[str, int]) -> list[str]:
            order = [
                "excluded_by_filters",
                "superseded_observation",
                "incompatible_property",
                "incompatible_units",
                "incompatible_measurement_basis",
            ]
            return [reason for reason in order if counts.get(reason, 0) > 0]

        if not active_numeric:
            result = _empty_stats(
                reason_counts=(
                    {"superseded_observation": len(superseded_numeric)}
                    if superseded_numeric
                    else {}
                )
            )
            if superseded_numeric:
                result["excluded_count"] = len(superseded_numeric)
                result["sample_exclusion_reason"] = "no_active_numeric_observations"
                result["exclusion_reasons"] = ["superseded_observation"]
            return result

        # Hard filters applied before grouping into a comparable property summary.
        filtered_candidates: list[MaterialPropertyObservation] = []
        filtered_excluded = 0
        for obs in active_numeric:
            if obs.observation_status != status_filter:
                filtered_excluded += 1
                continue
            if measurement_basis and obs.measurement_basis != measurement_basis:
                filtered_excluded += 1
                continue
            if organisation_id and obs.organisation_id != organisation_id:
                filtered_excluded += 1
                continue
            if facility_reference and obs.facility_reference != facility_reference:
                filtered_excluded += 1
                continue
            if (
                property_definition_id is not None
                and obs.property_definition_id != property_definition_id
            ):
                filtered_excluded += 1
                continue
            effective_date = _effective_date(obs)
            if start_dt and effective_date and effective_date < start_dt:
                filtered_excluded += 1
                continue
            if end_dt and effective_date and effective_date > end_dt:
                filtered_excluded += 1
                continue
            filtered_candidates.append(obs)

        reason_counts: dict[str, int] = defaultdict(int)
        if filtered_excluded:
            reason_counts["excluded_by_filters"] += filtered_excluded
        if superseded_numeric:
            reason_counts["superseded_observation"] += len(superseded_numeric)

        if not filtered_candidates:
            reasons = _ordered_reasons(reason_counts)
            result = _empty_stats(reason_counts=dict(reason_counts))
            result["excluded_count"] = sum(reason_counts.values())
            result["sample_exclusion_reason"] = "all_observations_excluded_by_filters"
            result["exclusion_reasons"] = reasons or [
                "all_observations_excluded_by_filters"
            ]
            return result

        # Group by property name and target the best-represented property.
        grouped: dict[str, list[MaterialPropertyObservation]] = defaultdict(list)
        display_names: dict[str, str] = {}
        for obs in filtered_candidates:
            name = (obs.property_name or obs.canonical_property or "").strip()
            key = name.lower()
            grouped[key].append(obs)
            display_names.setdefault(key, name)
        selected_key = min(grouped, key=lambda key: (-len(grouped[key]), key))
        selected_obs = grouped[selected_key]
        selected_property = display_names[selected_key]
        excluded_property = len(filtered_candidates) - len(selected_obs)
        if excluded_property:
            reason_counts["incompatible_property"] += excluded_property

        def _obs_unit(obs: MaterialPropertyObservation) -> str | None:
            unit = obs.canonical_unit or obs.raw_unit
            if unit and unit.strip():
                return unit.strip()
            return None

        # Choose the target unit: the most frequent explicit canonical unit.
        unit_counts = Counter(
            unit for unit in (_obs_unit(obs) for obs in selected_obs) if unit
        )
        if unit_counts:
            target_unit = min(
                unit_counts.items(), key=lambda item: (-item[1], item[0])
            )[0]
        else:
            target_unit = None

        # Keep only observations whose units are identical or explicitly convertible.
        unit_compatible: list[MaterialPropertyObservation] = []
        excluded_units = 0
        for obs in selected_obs:
            unit = _obs_unit(obs)
            if target_unit is None:
                # If no observation carries a unit, all are missing-unit and
                # compatible with each other.
                unit_compatible.append(obs)
                continue
            if unit is None:
                excluded_units += 1
                continue
            if _normalise_unit(unit) == _normalise_unit(target_unit):
                unit_compatible.append(obs)
                continue
            dim = _check_dimension_compatibility(selected_property, unit, target_unit)
            if (
                dim == DimensionCompatibility.CONVERTIBLE
                and _get_conversion_factor(unit, target_unit) is not None
            ):
                unit_compatible.append(obs)
            else:
                excluded_units += 1
        if excluded_units:
            reason_counts["incompatible_units"] += excluded_units

        # Select a single measurement basis unless the caller explicitly filtered.
        if measurement_basis:
            chosen_basis: str | None = measurement_basis
            basis_compatible = unit_compatible
            excluded_basis = 0
        else:
            basis_counts = Counter(
                obs.measurement_basis
                for obs in unit_compatible
                if obs.measurement_basis
            )
            if basis_counts:
                chosen_basis = min(
                    basis_counts.items(), key=lambda item: (-item[1], str(item[0]))
                )[0]
                basis_compatible = [
                    obs
                    for obs in unit_compatible
                    if obs.measurement_basis == chosen_basis
                ]
                excluded_basis = len(unit_compatible) - len(basis_compatible)
            else:
                chosen_basis = None
                basis_compatible = unit_compatible
                excluded_basis = 0
        if excluded_basis:
            reason_counts["incompatible_measurement_basis"] += excluded_basis

        included = basis_compatible
        reasons = _ordered_reasons(reason_counts)
        excluded_count = sum(reason_counts.values())

        if not included:
            result = _empty_stats(
                property_name=selected_property,
                target_unit=target_unit,
                chosen_basis=chosen_basis,
                reason_counts=dict(reason_counts),
                excluded_count=excluded_count,
            )
            result["sample_exclusion_reason"] = (
                "all_observations_excluded_by_filters"
                if "excluded_by_filters" in reasons
                else (reasons[0] if reasons else "all_observations_excluded_by_filters")
            )
            result["exclusion_reasons"] = reasons or [
                "all_observations_excluded_by_filters"
            ]
            return result

        conversion_factors: list[dict[str, Any]] = []
        values: list[float] = []
        for obs in included:
            base_value = (
                obs.normalised_value
                if obs.normalised_value is not None
                else obs.numeric_value
            )
            if base_value is None:
                continue
            value = float(base_value)
            unit = _obs_unit(obs)
            if (
                target_unit is not None
                and unit is not None
                and _normalise_unit(unit) != _normalise_unit(target_unit)
            ):
                factor = _get_conversion_factor(unit, target_unit)
                if factor is not None:
                    value = value * factor
                    entry = {
                        "from_unit": unit,
                        "to_unit": target_unit,
                        "factor": factor,
                    }
                    if entry not in conversion_factors:
                        conversion_factors.append(entry)
            values.append(value)

        n = len(values)
        min_val = min(values)
        max_val = max(values)

        sorted_values = sorted(values)

        def percentile(sorted_vals: list[float], p: float) -> float:
            """Calculate the p-th percentile using linear interpolation."""
            k = (len(sorted_vals) - 1) * p
            f = math.floor(k)
            c = math.ceil(k)
            if f == c:
                return sorted_vals[int(k)]
            d0 = sorted_vals[int(f)] * (c - k)
            d1 = sorted_vals[int(c)] * (k - f)
            return d0 + d1

        # Minimum sample requirements: min/max n>=1, mean/median n>=2,
        # sample standard deviation n>=3, IQR n>=4, percentiles n>=5.
        mean_val: float | None = None
        median_val: float | None = None
        std_dev: float | None = None
        iqr: float | None = None
        if n >= 2:
            mean_val = sum(values) / n
            if n % 2 == 1:
                median_val = sorted_values[n // 2]
            else:
                median_val = (sorted_values[n // 2 - 1] + sorted_values[n // 2]) / 2
        if n >= 3:
            assert mean_val is not None
            variance = sum((v - mean_val) ** 2 for v in values) / (n - 1)
            std_dev = math.sqrt(variance)
        if n >= 4:
            iqr = percentile(sorted_values, 0.75) - percentile(sorted_values, 0.25)
        if n >= 5:
            percentiles: dict[str, float | None] = {
                "10": percentile(sorted_values, 0.10),
                "25": percentile(sorted_values, 0.25),
                "50": median_val,
                "75": percentile(sorted_values, 0.75),
                "90": percentile(sorted_values, 0.90),
            }
        else:
            percentiles = {
                "10": None,
                "25": None,
                "50": None,
                "75": None,
                "90": None,
            }

        insufficient_statistics: list[str] = []
        if n < 2:
            insufficient_statistics.extend(["mean", "median"])
        if n < 3:
            insufficient_statistics.append("std_dev")
        if n < 4:
            insufficient_statistics.append("iqr")
        if n < 5:
            insufficient_statistics.append("percentiles")

        sample_reason = reasons[0] if reasons else None
        method_detail = (
            "Descriptive sample statistics over active numeric observations "
            "matching one property, one unit family and one measurement basis; "
            "statistics below minimum sample counts are omitted."
        )
        note: str | None = None
        if insufficient_statistics:
            method_detail = (
                f"Descriptive sample statistics for n={n}. Omitted due to "
                "insufficient sample count: "
                + ", ".join(insufficient_statistics)
                + ". Minimum requirements: n>=2 mean/median, n>=3 std dev, "
                "n>=4 IQR, n>=5 percentiles."
            )
            note = (
                f"Insufficient sample count (n={n}); omitted statistics: "
                + ", ".join(insufficient_statistics)
                + "."
            )
        return {
            "property": selected_property,
            "properties": [selected_property],
            "property_definition_id": str(included[0].property_definition_id),
            "unit": target_unit,
            "units": [target_unit] if target_unit else [],
            "measurement_basis": chosen_basis,
            "count": n,
            "observation_count": n,
            "excluded_count": excluded_count,
            "min": min_val,
            "max": max_val,
            "mean": mean_val,
            "median": median_val,
            "std_dev": std_dev,
            "iqr": iqr,
            "percentiles": percentiles,
            "insufficient_statistics": insufficient_statistics,
            "sample_exclusion_reason": sample_reason,
            "exclusion_reasons": reasons,
            "exclusion_breakdown": dict(reason_counts),
            "conversion_factors": conversion_factors,
            "statistical_method": "descriptive_statistics_sample",
            "statistical_method_detail": method_detail,
            "note": note,
            "applicable_filters": {
                "organisation": str(organisation_id) if organisation_id else None,
                "measurement_basis": measurement_basis,
                "selected_measurement_basis": chosen_basis,
                "property_definition_id": (
                    str(property_definition_id) if property_definition_id else None
                ),
                "status": status_filter,
                "start_date": start_dt.isoformat() if start_dt else None,
                "end_date": end_dt.isoformat() if end_dt else None,
                "facility_reference": facility_reference,
            },
            "time_window": {
                "start": start_dt.isoformat() if start_dt else None,
                "end": end_dt.isoformat() if end_dt else None,
            },
        }

    def get_completeness(self, profile_id: uuid.UUID) -> dict[str, Any]:
        """Get profile completeness assessment."""
        profile = self._profile_repo.get_by_id(profile_id)
        if profile is None:
            return {"error": "profile_not_found"}

        all_observations = list(
            self._session.scalars(
                select(MaterialPropertyObservation).where(
                    MaterialPropertyObservation.material_profile_id == profile_id
                )
            ).all()
        )
        observations = [obs for obs in all_observations if not obs.is_superseded]
        total_observations = len(observations)
        verified_observations = sum(
            1 for obs in observations if obs.observation_status == "VERIFIED"
        )
        observations_with_conditions = int(
            self._session.scalar(
                select(func.count(func.distinct(MaterialPropertyObservation.id)))
                .outerjoin(
                    MeasurementCondition,
                    MeasurementCondition.material_property_observation_id
                    == MaterialPropertyObservation.id,
                )
                .where(
                    MaterialPropertyObservation.material_profile_id == profile_id,
                    MaterialPropertyObservation.is_superseded.is_(False),
                    or_(
                        MaterialPropertyObservation.measurement_condition_id.isnot(
                            None
                        ),
                        MeasurementCondition.id.isnot(None),
                    ),
                )
            )
            or 0
        )
        observations_with_evidence = sum(
            1 for obs in observations if obs.evidence_record_id is not None
        )
        observations_with_extraction = sum(
            1 for obs in observations if obs.extraction_version_id is not None
        )
        observations_with_provenance = sum(
            1
            for obs in observations
            if obs.evidence_record_id is not None
            or obs.source_type is not None
            or obs.extraction_version_id is not None
        )

        names = [(obs.property_name or "").lower() for obs in observations]
        methods = [
            obs for obs in observations if obs.measurement_method or obs.test_standard
        ]

        def _has_any(keywords: list[str]) -> bool:
            return any(any(keyword in name for keyword in keywords) for name in names)

        dimensions = {
            "chemical_composition": _has_any(
                [
                    "composition",
                    "chemical",
                    "oxide",
                    "sio2",
                    "al2o3",
                    "fe2o3",
                    "cao",
                    "mgo",
                    "so3",
                    "loss on ignition",
                    "carbon",
                    "sulfur",
                ]
            ),
            "physical_properties": _has_any(
                [
                    "density",
                    "moisture",
                    "particle",
                    "grain",
                    "porosity",
                    "surface",
                    "specific gravity",
                    "bulk",
                    "fineness",
                    "absorption",
                ]
            ),
            "functional_properties": _has_any(
                [
                    "strength",
                    "pozzolan",
                    "hydraulic",
                    "conductivity",
                    "thermal",
                    "electrical",
                    "hardness",
                    "durability",
                    "reactivity",
                    "permeability",
                ]
            ),
            "operational_characteristics": _has_any(
                [
                    "operational",
                    "temperature",
                    "pressure",
                    "condition",
                    "process",
                    "handling",
                    "storage",
                ]
            )
            or any(obs.facility_reference is not None for obs in observations),
            "measurement_methods": len(methods) > 0,
            "provenance": observations_with_provenance > 0,
            "measurement_conditions": observations_with_conditions > 0,
        }

        completeness_factors: dict[str, Any] = {
            "profile_type": profile.profile_type,
            "total_observations": total_observations,
            "verified_observations": verified_observations,
            "observations_with_measurement_conditions": observations_with_conditions,
            "observations_with_evidence_linkage": observations_with_evidence,
            "observations_with_extraction_version": observations_with_extraction,
            "observations_with_provenance": observations_with_provenance,
            "dimensions": dimensions,
        }

        score_components: list[float] = []
        if total_observations > 0:
            score_components.append(30.0)
            score_components.append(25.0 * (verified_observations / total_observations))
            score_components.append(
                25.0 * (observations_with_conditions / total_observations)
            )
            score_components.append(
                20.0 * (observations_with_provenance / total_observations)
            )
        else:
            score_components = [0.0, 0.0, 0.0, 0.0]

        completeness_score = sum(score_components)

        return {
            "completeness_score": round(completeness_score, 1),
            "max_score": 100.0,
            "profile_type": profile.profile_type,
            "total_observations": total_observations,
            "verified_observations": verified_observations,
            "verification_rate": round(
                (
                    verified_observations / total_observations * 100
                    if total_observations > 0
                    else 0
                ),
                1,
            ),
            "observations_with_measurement_conditions": observations_with_conditions,
            "observations_with_evidence_linkage": observations_with_evidence,
            "observations_with_extraction_version": observations_with_extraction,
            "observations_with_provenance": observations_with_provenance,
            "completeness_factors": completeness_factors,
            "dimensions": dimensions,
        }
