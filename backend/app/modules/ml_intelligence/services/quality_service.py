"""Material quality service (Phase 9B).

Provides:
- Material quality profile aggregation (verified vs predicted vs supplier-reported).
- Quality history across observations.
- Quality consistency analysis (variation, coefficient of variation, trends).
- Integration with anomaly detection and property prediction.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.models.material_profile import MaterialProfile
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.models.quality import QualityReview
from app.modules.ml_intelligence.repositories.prediction_record_repository import (
    PredictionRecordRepository,
)
from app.modules.ml_intelligence.repositories.quality import (
    MaterialQualityAnomalyRepository,
    QualityReviewRepository,
)
from app.modules.ml_intelligence.services.anomaly_detection_service import (
    AnomalyDetectionService,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.property_prediction_service import (
    PropertyPredictionService,
)
from app.services.audit_service import record_audit_event

# Observation value categories (distinguish measurement provenance).
VALUE_CATEGORY_VERIFIED = "verified"
VALUE_CATEGORY_SUPPLIER = "supplier_reported"
VALUE_CATEGORY_EXTRACTED = "extracted_pending_review"
VALUE_CATEGORY_PREDICTED = "predicted"
VALUE_CATEGORY_INFERRED = "inferred"


class QualityService:
    """Material quality intelligence service."""

    def __init__(
        self,
        session: Session,
        dataset_service: DatasetService,
        anomaly_service: AnomalyDetectionService,
        prediction_service: PropertyPredictionService,
    ) -> None:
        self._session = session
        self._dataset_service = dataset_service
        self._anomaly_service = anomaly_service
        self._prediction_service = prediction_service
        self._anomalies = MaterialQualityAnomalyRepository(session)
        self._reviews = QualityReviewRepository(session)
        self._predictions = PredictionRecordRepository(session)

    # ---- Quality profile ----

    def get_quality_profile(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
    ) -> dict[str, Any]:
        """Build a consolidated material quality profile.

        Distinguishes verified laboratory measurements, supplier-reported
        measurements, extracted values pending review, predicted values and
        inferred values. These categories are never merged into a single
        indistinguishable value.
        """
        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        # Tenant isolation
        if (
            profile.organisation_id is not None
            and profile.organisation_id != organisation_id
        ):
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        # Get all observations for this profile
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == material_profile_id,
            MaterialPropertyObservation.is_superseded.is_(False),
        )
        observations = list(self._session.scalars(stmt).all())

        # Categorize observations by provenance
        verified_obs = []
        supplier_obs = []
        extracted_obs = []
        for obs in observations:
            obs_entry = {
                "observation_id": str(obs.id),
                "property_name": obs.property_name,
                "canonical_property": obs.canonical_property,
                "raw_value": obs.raw_value,
                "numeric_value": obs.numeric_value,
                "normalised_value": obs.normalised_value,
                "unit": obs.canonical_unit or obs.raw_unit,
                "measurement_method": obs.measurement_method,
                "test_standard": obs.test_standard,
                "observation_status": obs.observation_status,
                "confidence_score": obs.confidence_score,
                "observed_at": obs.observed_at.isoformat() if obs.observed_at else None,
                "evidence_record_id": str(obs.evidence_record_id)
                if obs.evidence_record_id
                else None,
                "source_type": obs.source_type,
            }
            if obs.observation_status == "VERIFIED":
                verified_obs.append(obs_entry)
            elif obs.source_type in ("supplier_reported", "SUPPLIER_REPORTED"):
                supplier_obs.append(obs_entry)
            elif obs.source_type in ("extracted", "EXTRACTED"):
                extracted_obs.append(obs_entry)
            else:
                # Default: treat as supplier-reported if not verified/extracted
                supplier_obs.append(obs_entry)

        # Get anomalies for this profile
        anomalies = self._anomalies.list(
            organisation_id=organisation_id,
            material_profile_id=material_profile_id,
            limit=100,
            offset=0,
        )
        anomaly_summary = {
            "total": len(anomalies),
            "by_severity": {},
            "by_review_status": {},
            "unreviewed_count": 0,
        }
        for a in anomalies:
            anomaly_summary["by_severity"][a.severity] = (
                anomaly_summary["by_severity"].get(a.severity, 0) + 1
            )
            anomaly_summary["by_review_status"][a.review_status] = (
                anomaly_summary["by_review_status"].get(a.review_status, 0) + 1
            )
            if a.review_status == "detected":
                anomaly_summary["unreviewed_count"] += 1

        # Get recent predictions for this profile's properties
        predictions = self._predictions.list(
            organisation_id=organisation_id,
            prediction_type="material_property_prediction",
            limit=50,
            offset=0,
        )
        # Filter predictions relevant to this profile (by input references)
        profile_predictions = []
        for p in predictions:
            refs = p.input_references or {}
            if refs.get("material_profile_id") == str(material_profile_id):
                profile_predictions.append(
                    {
                        "prediction_id": str(p.id),
                        "target_property": refs.get("target_property"),
                        "predicted_value": (
                            p.prediction_output.get("predicted_value")
                            if p.prediction_output
                            else None
                        ),
                        "unit": (
                            p.prediction_output.get("unit")
                            if p.prediction_output
                            else None
                        ),
                        "method": (
                            p.prediction_output.get("method")
                            if p.prediction_output
                            else None
                        ),
                        "confidence": p.confidence,
                        "uncertainty": p.uncertainty,
                        "prediction_timestamp": p.prediction_timestamp.isoformat()
                        if p.prediction_timestamp
                        else None,
                        "status": p.status,
                    }
                )

        # Property-level summary
        property_summary = self._build_property_summary(
            verified_obs, supplier_obs, extracted_obs
        )

        # Data completeness
        completeness = self._assess_completeness(observations)

        return {
            "material_profile_id": str(material_profile_id),
            "profile_name": profile.profile_name,
            "profile_type": profile.profile_type,
            "material_concept_id": str(profile.material_concept_id),
            "organisation_id": str(profile.organisation_id)
            if profile.organisation_id
            else None,
            "geographic_scope": profile.geographic_scope,
            "industrial_sector": profile.industrial_sector,
            "facility_reference": profile.facility_reference,
            "profile_status": profile.profile_status,
            "value_categories": {
                "verified": {
                    "count": len(verified_obs),
                    "observations": verified_obs,
                },
                "supplier_reported": {
                    "count": len(supplier_obs),
                    "observations": supplier_obs,
                },
                "extracted_pending_review": {
                    "count": len(extracted_obs),
                    "observations": extracted_obs,
                },
                "predicted": {
                    "count": len(profile_predictions),
                    "predictions": profile_predictions,
                },
                "inferred": {
                    "count": 0,
                    "predictions": [],
                    "note": "No inferred values computed; inferred category reserved for future use.",
                },
            },
            "property_summary": property_summary,
            "anomaly_summary": anomaly_summary,
            "completeness": completeness,
            "generated_at": datetime.now(UTC).isoformat(),
        }

    def _build_property_summary(
        self,
        verified: list[dict[str, Any]],
        supplier: list[dict[str, Any]],
        extracted: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build per-property summary distinguishing value categories."""
        properties: dict[str, dict[str, Any]] = {}

        def _add_obs(
            prop_map: dict[str, dict[str, Any]],
            obs: dict[str, Any],
            category: str,
        ) -> None:
            name = obs["canonical_property"] or obs["property_name"] or "unknown"
            if name not in prop_map:
                prop_map[name] = {
                    "property_name": name,
                    "verified_values": [],
                    "supplier_values": [],
                    "extracted_values": [],
                    "predicted_values": [],
                    "unit": None,
                }
            entry = prop_map[name]
            value = (
                obs["normalised_value"]
                if obs["normalised_value"] is not None
                else obs["numeric_value"]
            )
            if entry["unit"] is None:
                entry["unit"] = obs["unit"]
            if category == VALUE_CATEGORY_VERIFIED and value is not None:
                entry["verified_values"].append(
                    {
                        "value": value,
                        "observation_id": obs["observation_id"],
                        "observed_at": obs["observed_at"],
                    }
                )
            elif category == VALUE_CATEGORY_SUPPLIER and value is not None:
                entry["supplier_values"].append(
                    {
                        "value": value,
                        "observation_id": obs["observation_id"],
                        "observed_at": obs["observed_at"],
                    }
                )
            elif category == VALUE_CATEGORY_EXTRACTED and value is not None:
                entry["extracted_values"].append(
                    {
                        "value": value,
                        "observation_id": obs["observation_id"],
                        "observed_at": obs["observed_at"],
                    }
                )

        for obs in verified:
            _add_obs(properties, obs, VALUE_CATEGORY_VERIFIED)
        for obs in supplier:
            _add_obs(properties, obs, VALUE_CATEGORY_SUPPLIER)
        for obs in extracted:
            _add_obs(properties, obs, VALUE_CATEGORY_EXTRACTED)

        # Compute per-property statistics for verified values
        for entry in properties.values():
            verified_vals = [v["value"] for v in entry["verified_values"]]
            if verified_vals:
                arr = np.array(verified_vals)
                entry["verified_statistics"] = {
                    "count": len(verified_vals),
                    "mean": float(np.mean(arr)),
                    "median": float(np.median(arr)),
                    "std_dev": float(np.std(arr)) if len(arr) > 1 else 0.0,
                    "min": float(np.min(arr)),
                    "max": float(np.max(arr)),
                    "coefficient_of_variation": (
                        float(np.std(arr) / np.mean(arr)) if np.mean(arr) != 0 else None
                    ),
                }
            else:
                entry["verified_statistics"] = None

        return {
            "total_properties": len(properties),
            "properties": list(properties.values()),
        }

    def _assess_completeness(
        self, observations: list[MaterialPropertyObservation]
    ) -> dict[str, Any]:
        """Assess data completeness for a material profile."""
        total = len(observations)
        if total == 0:
            return {
                "total_observations": 0,
                "verified_count": 0,
                "completeness_score": 0.0,
                "missing_properties": [],
                "note": "No observations available.",
            }

        verified_count = sum(
            1 for o in observations if o.observation_status == "VERIFIED"
        )
        has_method = sum(1 for o in observations if o.measurement_method)
        has_standard = sum(1 for o in observations if o.test_standard)
        has_evidence = sum(1 for o in observations if o.evidence_record_id)
        has_unit = sum(1 for o in observations if o.canonical_unit or o.raw_unit)

        score = 0.0
        if total > 0:
            score += 30.0 * (verified_count / total)
            score += 25.0 * (has_method / total)
            score += 20.0 * (has_standard / total)
            score += 15.0 * (has_evidence / total)
            score += 10.0 * (has_unit / total)

        return {
            "total_observations": total,
            "verified_count": verified_count,
            "verification_rate": round(verified_count / total * 100, 1),
            "has_measurement_method_rate": round(has_method / total * 100, 1),
            "has_test_standard_rate": round(has_standard / total * 100, 1),
            "has_evidence_linkage_rate": round(has_evidence / total * 100, 1),
            "has_unit_rate": round(has_unit / total * 100, 1),
            "completeness_score": round(score, 1),
        }

    # ---- Quality history ----

    def get_quality_history(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
        property_name: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Get quality history (observations over time) for a material profile."""
        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )
        if (
            profile.organisation_id is not None
            and profile.organisation_id != organisation_id
        ):
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == material_profile_id,
            MaterialPropertyObservation.is_superseded.is_(False),
        )
        if property_name:
            stmt = stmt.where(
                MaterialPropertyObservation.property_name == property_name
            )
        stmt = stmt.order_by(MaterialPropertyObservation.observed_at.desc()).limit(
            limit
        )

        observations = list(self._session.scalars(stmt).all())

        history = []
        for obs in observations:
            history.append(
                {
                    "observation_id": str(obs.id),
                    "property_name": obs.property_name,
                    "canonical_property": obs.canonical_property,
                    "value": obs.normalised_value
                    if obs.normalised_value is not None
                    else obs.numeric_value,
                    "unit": obs.canonical_unit or obs.raw_unit,
                    "observation_status": obs.observation_status,
                    "confidence_score": obs.confidence_score,
                    "measurement_method": obs.measurement_method,
                    "test_standard": obs.test_standard,
                    "observed_at": obs.observed_at.isoformat()
                    if obs.observed_at
                    else None,
                    "evidence_record_id": str(obs.evidence_record_id)
                    if obs.evidence_record_id
                    else None,
                    "is_superseded": obs.is_superseded,
                }
            )

        return {
            "material_profile_id": str(material_profile_id),
            "property_name": property_name,
            "total_records": len(history),
            "history": history,
        }

    # ---- Quality consistency ----

    def get_quality_consistency(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
        property_name: str | None = None,
    ) -> dict[str, Any]:
        """Analyze quality consistency for a material profile.

        Computes variation statistics (mean, std dev, coefficient of variation,
        min/max) across observations for each property. Distinguishes verified
        observations from other categories.
        """
        profile = self._session.get(MaterialProfile, material_profile_id)
        if profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )
        if (
            profile.organisation_id is not None
            and profile.organisation_id != organisation_id
        ):
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.material_profile_id == material_profile_id,
            MaterialPropertyObservation.is_superseded.is_(False),
        )
        if property_name:
            stmt = stmt.where(
                MaterialPropertyObservation.property_name == property_name
            )
        observations = list(self._session.scalars(stmt).all())

        # Group by property
        grouped: dict[str, list[MaterialPropertyObservation]] = {}
        for obs in observations:
            name = obs.canonical_property or obs.property_name or "unknown"
            grouped.setdefault(name, []).append(obs)

        consistency = {}
        for name, obs_list in grouped.items():
            verified = [o for o in obs_list if o.observation_status == "VERIFIED"]
            all_vals = []
            verified_vals = []
            for o in obs_list:
                val = (
                    o.normalised_value
                    if o.normalised_value is not None
                    else o.numeric_value
                )
                if val is not None:
                    all_vals.append(float(val))
            for o in verified:
                val = (
                    o.normalised_value
                    if o.normalised_value is not None
                    else o.numeric_value
                )
                if val is not None:
                    verified_vals.append(float(val))

            unit = None
            for o in obs_list:
                if o.canonical_unit or o.raw_unit:
                    unit = o.canonical_unit or o.raw_unit
                    break

            entry: dict[str, Any] = {
                "property_name": name,
                "unit": unit,
                "total_observations": len(obs_list),
                "verified_observations": len(verified),
                "values_with_numbers": len(all_vals),
                "verified_values_with_numbers": len(verified_vals),
            }

            if all_vals:
                arr = np.array(all_vals)
                entry["all_statistics"] = {
                    "mean": float(np.mean(arr)),
                    "median": float(np.median(arr)),
                    "std_dev": float(np.std(arr)) if len(arr) > 1 else 0.0,
                    "min": float(np.min(arr)),
                    "max": float(np.max(arr)),
                    "coefficient_of_variation": (
                        float(np.std(arr) / np.mean(arr)) if np.mean(arr) != 0 else None
                    ),
                    "observation_count": len(all_vals),
                }
                # Consistency classification based on CV
                cv = entry["all_statistics"]["coefficient_of_variation"]
                if cv is None:
                    entry["consistency"] = "indeterminate"
                elif cv < 0.05:
                    entry["consistency"] = "high"
                elif cv < 0.15:
                    entry["consistency"] = "moderate"
                else:
                    entry["consistency"] = "low"
            else:
                entry["all_statistics"] = None
                entry["consistency"] = "insufficient_data"

            if verified_vals:
                varr = np.array(verified_vals)
                entry["verified_statistics"] = {
                    "mean": float(np.mean(varr)),
                    "median": float(np.median(varr)),
                    "std_dev": float(np.std(varr)) if len(varr) > 1 else 0.0,
                    "min": float(np.min(varr)),
                    "max": float(np.max(varr)),
                    "coefficient_of_variation": (
                        float(np.std(varr) / np.mean(varr))
                        if np.mean(varr) != 0
                        else None
                    ),
                    "observation_count": len(verified_vals),
                }
            else:
                entry["verified_statistics"] = None

            consistency[name] = entry

        # Overall consistency
        high_count = sum(1 for v in consistency.values() if v["consistency"] == "high")
        moderate_count = sum(
            1 for v in consistency.values() if v["consistency"] == "moderate"
        )
        low_count = sum(1 for v in consistency.values() if v["consistency"] == "low")
        insufficient_count = sum(
            1 for v in consistency.values() if v["consistency"] == "insufficient_data"
        )

        return {
            "material_profile_id": str(material_profile_id),
            "property_name": property_name,
            "total_properties": len(consistency),
            "consistency_summary": {
                "high": high_count,
                "moderate": moderate_count,
                "low": low_count,
                "insufficient_data": insufficient_count,
            },
            "overall_consistency": (
                "high"
                if low_count == 0 and insufficient_count == 0 and high_count > 0
                else "moderate"
                if low_count == 0
                else "low"
                if high_count + moderate_count > 0
                else "insufficient_data"
            ),
            "properties": consistency,
            "generated_at": datetime.now(UTC).isoformat(),
        }

    # ---- Quality review workflow for predictions ----

    def review_prediction(
        self,
        *,
        prediction_record_id: UUID,
        organisation_id: UUID,
        review_status: str,
        reviewer_user_id: UUID,
        review_notes: str | None = None,
        evidence_references: list[str] | None = None,
    ) -> Any | None:
        """Review a material property prediction."""
        valid_statuses = frozenset(
            {"pending", "approved", "rejected", "needs_revision"}
        )
        if review_status not in valid_statuses:
            raise ValidationError(
                "invalid_review_status",
                f"review_status must be one of {sorted(valid_statuses)}",
            )

        record = self._predictions.get_by_id(prediction_record_id, organisation_id)
        if record is None:
            return None

        review = QualityReview(
            organisation_id=organisation_id,
            prediction_record_id=prediction_record_id,
            review_status=review_status,
            reviewer_user_id=reviewer_user_id,
            review_notes=review_notes,
            evidence_references=evidence_references or [],
            reviewed_at=datetime.now(UTC),
        )
        self._reviews.add(review)

        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=reviewer_user_id,
            action="ml.quality_prediction_reviewed",
            entity_type="prediction_record",
            entity_id=prediction_record_id,
            metadata={
                "prediction_type": record.prediction_type,
                "new_status": review_status,
                "reviewer_user_id": str(reviewer_user_id),
            },
        )
        self._session.commit()
        self._session.refresh(review)
        return review

    def list_prediction_reviews(
        self,
        *,
        organisation_id: UUID,
        prediction_record_id: UUID | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Any]:
        """List quality reviews for predictions."""
        return self._reviews.list(
            organisation_id=organisation_id,
            prediction_record_id=prediction_record_id,
            review_status=review_status,
            limit=limit,
            offset=offset,
        )
