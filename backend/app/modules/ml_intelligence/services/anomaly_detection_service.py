"""Anomaly detection service (Phase 9B).

Implements anomaly detection for material observations using:
- Isolation Forest (scikit-learn)
- Local Outlier Factor (scikit-learn)
- Robust Z-score (NumPy)

An unusual measurement is NOT automatically an invalid measurement.
Anomaly detection creates an additional intelligence signal, not a
replacement for scientific observations.

Detected anomalies are persisted to ``material_quality_anomalies`` with a
human-review workflow (DETECTED → UNDER_REVIEW → CONFIRMED / DISMISSED /
NEEDS_LAB_TEST).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.models.quality import (
    AnomalyReview,
    MaterialQualityAnomaly,
)
from app.modules.ml_intelligence.repositories.quality import (
    AnomalyReviewRepository,
    MaterialQualityAnomalyRepository,
)
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.services.audit_service import record_audit_event

VALID_DETECTION_METHODS = frozenset({"robust_zscore", "isolation_forest", "lof"})
VALID_SEVERITIES = frozenset({"info", "low", "medium", "high", "critical"})
VALID_REVIEW_STATUSES = frozenset(
    {"detected", "under_review", "confirmed", "dismissed", "needs_lab_test"}
)


class AnomalyDetectionService:
    """Anomaly detection for material property observations."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service
        self._anomalies = MaterialQualityAnomalyRepository(session)
        self._reviews = AnomalyReviewRepository(session)

    # ---- Single-property anomaly detection ----

    def detect_univariate_anomalies(
        self,
        *,
        organisation_id: UUID,
        property_name: str,
        method: str = "robust_zscore",
        threshold: float = 3.0,
        material_profile_id: UUID | None = None,
        persist: bool = False,
    ) -> dict[str, Any]:
        """Detect anomalies in a single property's observations.

        Args:
            property_name: The property name to analyze (e.g., "SiO2 content").
            method: "robust_zscore" (default), "isolation_forest", "lof".
            threshold: Z-score threshold for robust_zscore method.
            material_profile_id: Optional filter by material profile.
            persist: If True, save detected anomalies to the database.

        Returns:
            Dict with anomaly results, per-observation scores, and summary.
        """
        if method not in VALID_DETECTION_METHODS:
            raise ValidationError(
                "invalid_method",
                f"Unknown method '{method}'. Use 'robust_zscore', 'isolation_forest', or 'lof'.",
            )

        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            MaterialPropertyObservation.property_name == property_name,
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialPropertyObservation.material_profile_id == material_profile_id
            )

        observations = list(self._session.scalars(stmt).all())
        if len(observations) < 3:
            raise ValidationError(
                "insufficient_data",
                f"Need at least 3 observations for anomaly detection, got {len(observations)}.",
            )

        # Extract numeric values
        values = []
        obs_ids = []
        obs_by_id: dict[str, MaterialPropertyObservation] = {}
        for obs in observations:
            val = (
                obs.normalised_value
                if obs.normalised_value is not None
                else obs.numeric_value
            )
            if val is not None:
                values.append(float(val))
                obs_ids.append(str(obs.id))
                obs_by_id[str(obs.id)] = obs

        if len(values) < 3:
            raise ValidationError(
                "insufficient_numeric_data",
                "Need at least 3 numeric observations for anomaly detection.",
            )

        values_arr = np.array(values).reshape(-1, 1)

        if method == "robust_zscore":
            result = self._robust_zscore_anomalies(values_arr, obs_ids, threshold)
        elif method == "isolation_forest":
            result = self._isolation_forest_anomalies(values_arr, obs_ids)
        elif method == "lof":
            result = self._lof_anomalies(values_arr, obs_ids)
        else:  # pragma: no cover - guarded above
            raise ValidationError(
                "invalid_method",
                f"Unknown method '{method}'.",
            )

        result["property_name"] = property_name
        result["method"] = method
        result["threshold"] = threshold if method == "robust_zscore" else None
        result["observation_count"] = len(observations)
        result["numeric_count"] = len(values)
        result["material_profile_id"] = (
            str(material_profile_id) if material_profile_id else None
        )

        if persist:
            self._persist_univariate_anomalies(
                organisation_id=organisation_id,
                property_name=property_name,
                material_profile_id=material_profile_id,
                method=method,
                threshold=threshold,
                anomaly_result=result,
                observations_by_id=obs_by_id,
                all_obs_ids=obs_ids,
            )

        return result

    # ---- Persistence ----

    def _persist_univariate_anomalies(
        self,
        *,
        organisation_id: UUID,
        property_name: str,
        material_profile_id: UUID | None,
        method: str,
        threshold: float | None,
        anomaly_result: dict[str, Any],
        observations_by_id: dict[str, MaterialPropertyObservation],
        all_obs_ids: list[str],
    ) -> list[MaterialQualityAnomaly]:
        """Persist detected univariate anomalies as anomaly records."""
        anomaly_ids = anomaly_result.get("anomaly_observation_ids", [])
        anomaly_scores = anomaly_result.get("anomaly_scores", {})
        is_anomaly = anomaly_result.get("is_anomaly", {})

        created: list[MaterialQualityAnomaly] = []
        for obs_id_str in anomaly_ids:
            obs = observations_by_id.get(obs_id_str)
            if obs is None:
                continue

            score = float(anomaly_scores.get(obs_id_str, 0.0))
            severity = self._score_to_severity(score)

            # Compute expected range from normal (non-anomalous) values
            normal_values = [
                float(anomaly_scores.get(oid, 0.0))
                for oid in all_obs_ids
                if not is_anomaly.get(oid, False)
            ]
            expected_min = None
            expected_max = None
            if normal_values:
                expected_min = min(normal_values)
                expected_max = max(normal_values)

            anomaly = MaterialQualityAnomaly(
                organisation_id=organisation_id,
                material_profile_id=obs.material_profile_id,
                material_concept_id=obs.material_concept_id,
                observation_id=obs.id,
                property_name=property_name,
                observed_value=(
                    obs.normalised_value
                    if obs.normalised_value is not None
                    else obs.numeric_value
                ),
                unit=obs.canonical_unit or obs.raw_unit,
                expected_min=expected_min,
                expected_max=expected_max,
                detection_method=method,
                anomaly_score=score,
                severity=severity,
                explanation=(
                    f"{method} detected {property_name} value "
                    f"{obs.normalised_value if obs.normalised_value is not None else obs.numeric_value} "
                    f"as anomalous (score={score:.3f})."
                ),
                supporting_observation_ids=[
                    oid for oid in all_obs_ids if oid != obs_id_str
                ],
                review_status="detected",
                detection_timestamp=datetime.now(UTC),
                model_version="baseline-1.0",
            )
            self._anomalies.add(anomaly)
            created.append(anomaly)

        if created:
            record_audit_event(
                self._session,
                organisation_id=organisation_id,
                actor_user_id=None,
                action="ml.anomalies_detected",
                entity_type="material_quality_anomaly",
                entity_id=created[0].id,
                metadata={
                    "property_name": property_name,
                    "method": method,
                    "anomaly_count": len(created),
                    "anomaly_ids": [str(a.id) for a in created],
                },
            )
            self._session.commit()
            for a in created:
                self._session.refresh(a)

        return created

    @staticmethod
    def _score_to_severity(score: float) -> str:
        """Convert an anomaly score to a severity level."""
        if score >= 4.0:
            return "critical"
        if score >= 3.0:
            return "high"
        if score >= 2.0:
            return "medium"
        if score >= 1.0:
            return "low"
        return "info"

    # ---- Multivariate anomaly detection ----

    def detect_multivariate_anomalies(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
        method: str = "isolation_forest",
        contamination: float = 0.1,
        persist: bool = False,
    ) -> dict[str, Any]:
        """Detect anomalies across multiple properties for a material profile.

        Uses all numeric observations for a material profile to detect
        multivariate outliers.
        """
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            MaterialPropertyObservation.material_profile_id == material_profile_id,
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )

        observations = list(self._session.scalars(stmt).all())
        if len(observations) < 5:
            raise ValidationError(
                "insufficient_data",
                "Need at least 5 observations for multivariate anomaly detection.",
            )

        # Pivot observations: rows = observations, columns = properties
        df = pd.DataFrame(
            [
                {
                    "observation_id": str(obs.id),
                    "property_name": obs.property_name or "",
                    "value": obs.normalised_value
                    if obs.normalised_value is not None
                    else obs.numeric_value,
                }
                for obs in observations
                if (obs.normalised_value is not None or obs.numeric_value is not None)
            ]
        )

        if len(df) < 5:
            raise ValidationError(
                "insufficient_numeric_data",
                "Need at least 5 numeric observations for multivariate detection.",
            )

        # Pivot to wide format
        pivot = df.pivot_table(
            index="observation_id",
            columns="property_name",
            values="value",
            aggfunc="first",
        )

        # Drop observations with too many missing values
        pivot = pivot.dropna(thresh=max(2, len(pivot.columns) // 2))

        if len(pivot) < 3:
            raise ValidationError(
                "insufficient_complete_data",
                "Not enough observations with sufficient property coverage.",
            )

        feature_cols = pivot.columns.tolist()
        X = pivot.values

        if method == "isolation_forest":
            model = IsolationForest(
                contamination=contamination, random_state=42, n_estimators=100
            )
            anomaly_labels = model.fit_predict(X)
            anomaly_scores = model.decision_function(X)
        elif method == "lof":
            n_neighbors = min(20, len(pivot) - 1)
            model = LocalOutlierFactor(
                n_neighbors=n_neighbors, contamination=contamination
            )
            anomaly_labels = model.fit_predict(X)
            anomaly_scores = -model.negative_outlier_factor_  # higher = more anomalous
        else:  # pragma: no cover - guarded by caller
            raise ValidationError(
                "invalid_method",
                f"Multivariate method '{method}' not supported. Use 'isolation_forest' or 'lof'.",
            )

        # Build results
        anomaly_obs_ids = pivot.index[anomaly_labels == -1].tolist()
        normal_obs_ids = pivot.index[anomaly_labels == 1].tolist()

        result = {
            "material_profile_id": str(material_profile_id),
            "method": method,
            "contamination": contamination,
            "observation_count": len(pivot),
            "feature_count": len(feature_cols),
            "features": feature_cols,
            "anomaly_count": len(anomaly_obs_ids),
            "normal_count": len(normal_obs_ids),
            "anomaly_observation_ids": anomaly_obs_ids,
            "normal_observation_ids": normal_obs_ids,
            "anomaly_scores": {
                str(obs_id): float(score)
                for obs_id, score in zip(pivot.index, anomaly_scores)
            },
            "is_anomaly": {
                str(obs_id): bool(label == -1)
                for obs_id, label in zip(pivot.index, anomaly_labels)
            },
        }

        if persist:
            self._persist_multivariate_anomalies(
                organisation_id=organisation_id,
                material_profile_id=material_profile_id,
                method=method,
                anomaly_result=result,
                observations_by_id={str(obs.id): obs for obs in observations},
            )

        return result

    def _persist_multivariate_anomalies(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID,
        method: str,
        anomaly_result: dict[str, Any],
        observations_by_id: dict[str, MaterialPropertyObservation],
    ) -> list[MaterialQualityAnomaly]:
        """Persist detected multivariate anomalies as anomaly records."""
        anomaly_ids = anomaly_result.get("anomaly_observation_ids", [])
        anomaly_scores = anomaly_result.get("anomaly_scores", {})

        created: list[MaterialQualityAnomaly] = []
        for obs_id_str in anomaly_ids:
            obs = observations_by_id.get(obs_id_str)
            if obs is None:
                continue

            score = float(anomaly_scores.get(obs_id_str, 0.0))
            severity = self._score_to_severity(score)

            anomaly = MaterialQualityAnomaly(
                organisation_id=organisation_id,
                material_profile_id=material_profile_id,
                material_concept_id=obs.material_concept_id,
                observation_id=obs.id,
                property_name="multivariate",
                observed_value=(
                    obs.normalised_value
                    if obs.normalised_value is not None
                    else obs.numeric_value
                ),
                unit=obs.canonical_unit or obs.raw_unit,
                detection_method=method,
                anomaly_score=score,
                severity=severity,
                explanation=(
                    f"{method} multivariate anomaly detected for observation "
                    f"on profile {material_profile_id} (score={score:.3f})."
                ),
                supporting_observation_ids=[
                    oid
                    for oid in anomaly_result.get("anomaly_observation_ids", [])
                    if oid != obs_id_str
                ],
                review_status="detected",
                detection_timestamp=datetime.now(UTC),
                model_version="baseline-1.0",
            )
            self._anomalies.add(anomaly)
            created.append(anomaly)

        if created:
            record_audit_event(
                self._session,
                organisation_id=organisation_id,
                actor_user_id=None,
                action="ml.anomalies_detected",
                entity_type="material_quality_anomaly",
                entity_id=created[0].id,
                metadata={
                    "material_profile_id": str(material_profile_id),
                    "method": method,
                    "anomaly_count": len(created),
                    "anomaly_ids": [str(a.id) for a in created],
                },
            )
            self._session.commit()
            for a in created:
                self._session.refresh(a)

        return created

    # ---- Grouping by material category / application ----

    def detect_anomalies_by_group(
        self,
        *,
        organisation_id: UUID,
        group_by: str = "material_profile_id",
        method: str = "robust_zscore",
        threshold: float = 3.0,
    ) -> dict[str, Any]:
        """Run anomaly detection grouped by a dimension.

        group_by: "material_profile_id", "measurement_method", "test_standard".
        """
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            ),
        )

        observations = list(self._session.scalars(stmt).all())
        if not observations:
            return {"groups": {}, "total_groups": 0, "total_anomalies": 0}

        # Group observations
        groups: dict[str, list[Any]] = {}
        for obs in observations:
            key = getattr(obs, group_by, None) or "unknown"
            groups.setdefault(str(key), []).append(obs)

        results: dict[str, Any] = {}
        total_anomalies = 0

        for group_key, group_obs in groups.items():
            # Group by property within each group
            property_groups: dict[str, list[Any]] = {}
            for obs in group_obs:
                prop = obs.property_name or "unknown"
                property_groups.setdefault(prop, []).append(obs)

            group_anomalies = 0
            group_results: dict[str, Any] = {}

            for prop_name, prop_obs in property_groups.items():
                numeric_vals = []
                prop_obs_ids = []
                for o in prop_obs:
                    val = (
                        o.normalised_value
                        if o.normalised_value is not None
                        else o.numeric_value
                    )
                    if val is not None:
                        numeric_vals.append(float(val))
                        prop_obs_ids.append(str(o.id))

                if len(numeric_vals) < 3:
                    continue

                vals_arr = np.array(numeric_vals).reshape(-1, 1)

                if method == "robust_zscore":
                    prop_result = self._robust_zscore_anomalies(
                        vals_arr, prop_obs_ids, threshold
                    )
                elif method == "isolation_forest":
                    prop_result = self._isolation_forest_anomalies(
                        vals_arr, prop_obs_ids
                    )
                elif method == "lof":
                    prop_result = self._lof_anomalies(vals_arr, prop_obs_ids)
                else:
                    continue

                group_anomalies += prop_result["anomaly_count"]
                group_results[prop_name] = prop_result

            total_anomalies += group_anomalies
            results[group_key] = {
                "observation_count": len(group_obs),
                "property_count": len(property_groups),
                "anomaly_count": group_anomalies,
                "properties": group_results,
            }

        return {
            "group_by": group_by,
            "method": method,
            "threshold": threshold,
            "total_groups": len(results),
            "total_anomalies": total_anomalies,
            "groups": results,
        }

    # ---- Anomaly retrieval and review ----

    def list_anomalies(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID | None = None,
        review_status: str | None = None,
        severity: str | None = None,
        detection_method: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[MaterialQualityAnomaly]:
        """List anomalies for an organisation with optional filters."""
        return self._anomalies.list(
            organisation_id=organisation_id,
            material_profile_id=material_profile_id,
            review_status=review_status,
            severity=severity,
            detection_method=detection_method,
            limit=limit,
            offset=offset,
        )

    def get_anomaly(
        self, anomaly_id: UUID, organisation_id: UUID
    ) -> MaterialQualityAnomaly | None:
        """Get an anomaly by ID with tenant isolation."""
        return self._anomalies.get_by_id(anomaly_id, organisation_id)

    def review_anomaly(
        self,
        *,
        anomaly_id: UUID,
        organisation_id: UUID,
        review_status: str,
        reviewer_user_id: UUID,
        review_notes: str | None = None,
        evidence_references: list[str] | None = None,
    ) -> MaterialQualityAnomaly | None:
        """Review an anomaly: change its review status and record the review."""
        if review_status not in VALID_REVIEW_STATUSES:
            raise ValidationError(
                "invalid_review_status",
                f"review_status must be one of {sorted(VALID_REVIEW_STATUSES)}",
            )

        anomaly = self._anomalies.get_by_id(anomaly_id, organisation_id)
        if anomaly is None:
            return None

        anomaly.review_status = review_status
        anomaly.reviewer_user_id = reviewer_user_id
        anomaly.reviewed_at = datetime.now(UTC)
        anomaly.review_notes = review_notes
        self._anomalies.update(anomaly)

        # Create review record
        review = AnomalyReview(
            organisation_id=organisation_id,
            anomaly_id=anomaly_id,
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
            action="ml.anomaly_reviewed",
            entity_type="material_quality_anomaly",
            entity_id=anomaly_id,
            metadata={
                "property_name": anomaly.property_name,
                "new_status": review_status,
                "reviewer_user_id": str(reviewer_user_id),
            },
        )
        self._session.commit()
        self._session.refresh(anomaly)
        return anomaly

    # ---- Algorithm implementations ----

    @staticmethod
    def _robust_zscore_anomalies(
        values: np.ndarray, obs_ids: list[str], threshold: float
    ) -> dict[str, Any]:
        """Robust Z-score using median and MAD."""
        median = np.median(values)
        mad = np.median(np.abs(values - median))
        if mad == 0:
            mad = np.std(values)  # fallback if MAD is zero
        if mad == 0:
            # All values identical - no anomalies
            return {
                "anomaly_count": 0,
                "anomaly_observation_ids": [],
                "anomaly_scores": {oid: 0.0 for oid in obs_ids},
                "is_anomaly": {oid: False for oid in obs_ids},
                "method": "robust_zscore",
            }

        # Robust Z-score: 0.6745 * (x - median) / MAD
        z_scores = 0.6745 * (values.flatten() - median) / mad
        anomaly_mask = np.abs(z_scores) > threshold

        anomaly_ids = [obs_ids[i] for i in range(len(obs_ids)) if anomaly_mask[i]]

        return {
            "anomaly_count": int(anomaly_mask.sum()),
            "anomaly_observation_ids": anomaly_ids,
            "anomaly_scores": {
                str(obs_ids[i]): float(abs(z_scores[i])) for i in range(len(obs_ids))
            },
            "is_anomaly": {
                str(obs_ids[i]): bool(anomaly_mask[i]) for i in range(len(obs_ids))
            },
            "z_scores": {
                str(obs_ids[i]): float(z_scores[i]) for i in range(len(obs_ids))
            },
            "method": "robust_zscore",
            "median": float(median),
            "mad": float(mad),
        }

    @staticmethod
    def _isolation_forest_anomalies(
        values: np.ndarray, obs_ids: list[str]
    ) -> dict[str, Any]:
        """Isolation Forest anomaly detection."""
        n_samples = len(values)
        contamination = min(0.1, max(0.01, 1.0 / n_samples))
        model = IsolationForest(
            contamination=contamination, random_state=42, n_estimators=100
        )
        labels = model.fit_predict(values)
        scores = model.decision_function(values)

        anomaly_ids = [obs_ids[i] for i in range(len(obs_ids)) if labels[i] == -1]

        return {
            "anomaly_count": int((labels == -1).sum()),
            "anomaly_observation_ids": anomaly_ids,
            "anomaly_scores": {
                str(obs_ids[i]): float(-scores[i]) for i in range(len(obs_ids))
            },  # negate so higher = more anomalous
            "is_anomaly": {
                str(obs_ids[i]): bool(labels[i] == -1) for i in range(len(obs_ids))
            },
            "method": "isolation_forest",
            "contamination": contamination,
        }

    @staticmethod
    def _lof_anomalies(values: np.ndarray, obs_ids: list[str]) -> dict[str, Any]:
        """Local Outlier Factor anomaly detection."""
        n_samples = len(values)
        n_neighbors = min(20, n_samples - 1)
        n_neighbors = max(n_neighbors, 1)
        model = LocalOutlierFactor(n_neighbors=n_neighbors, contamination="auto")
        labels = model.fit_predict(values)
        scores = -model.negative_outlier_factor_  # higher = more anomalous

        anomaly_ids = [obs_ids[i] for i in range(len(obs_ids)) if labels[i] == -1]

        return {
            "anomaly_count": int((labels == -1).sum()),
            "anomaly_observation_ids": anomaly_ids,
            "anomaly_scores": {
                str(obs_ids[i]): float(scores[i]) for i in range(len(obs_ids))
            },
            "is_anomaly": {
                str(obs_ids[i]): bool(labels[i] == -1) for i in range(len(obs_ids))
            },
            "method": "lof",
            "n_neighbors": n_neighbors,
        }
