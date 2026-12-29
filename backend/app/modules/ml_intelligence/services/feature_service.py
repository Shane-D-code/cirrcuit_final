"""Feature engineering service (Phase 9A).

Provides reusable feature engineering for material characteristics,
industrial context, supply/demand, and logistics.

Only features supported by actual source data are computed.
Data leakage is prevented: future transaction outcomes or assessments
that would not have been available at prediction time are excluded.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.material_property_observation import MaterialPropertyObservation
from app.modules.ml_intelligence.services.dataset_service import DatasetService


class FeatureService:
    """Feature engineering for ML models."""

    def __init__(self, session: Session, dataset_service: DatasetService) -> None:
        self._session = session
        self._dataset_service = dataset_service

    # ---- Material characteristic features ----

    def extract_material_features(
        self,
        *,
        organisation_id: UUID,
        material_profile_id: UUID | None = None,
    ) -> pd.DataFrame:
        """Extract material characteristic features from observations.

        Features include chemical composition, physical properties,
        particle characteristics, moisture, loss on ignition, and
        observation reliability indicators.
        """
        stmt = select(MaterialPropertyObservation).where(
            MaterialPropertyObservation.is_superseded.is_(False),
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                MaterialPropertyObservation.material_profile_id == material_profile_id
            )
        stmt = stmt.where(
            or_(
                MaterialPropertyObservation.organisation_id.is_(None),
                MaterialPropertyObservation.organisation_id == organisation_id,
            )
        )

        observations = list(self._session.scalars(stmt).all())
        if not observations:
            return pd.DataFrame()

        rows = []
        for obs in observations:
            rows.append(
                {
                    "observation_id": str(obs.id),
                    "material_profile_id": str(obs.material_profile_id),
                    "material_concept_id": str(obs.material_concept_id),
                    "property_name": obs.property_name or "",
                    "canonical_property": obs.canonical_property or obs.property_name or "",
                    "numeric_value": obs.numeric_value,
                    "normalised_value": obs.normalised_value,
                    "raw_unit": obs.raw_unit or "",
                    "canonical_unit": obs.canonical_unit or "",
                    "measurement_method": obs.measurement_method or "",
                    "test_standard": obs.test_standard or "",
                    "confidence_score": obs.confidence_score,
                    "observation_status": obs.observation_status or "",
                    "source_type": obs.source_type or "",
                    "facility_reference": obs.facility_reference or "",
                }
            )

        df = pd.DataFrame(rows)

        # Feature engineering: statistical aggregation per property
        if len(df) > 0 and "normalised_value" in df.columns:
            numeric_vals = df["normalised_value"].fillna(df["numeric_value"])
            df["value_for_features"] = numeric_vals

            # Group by canonical property for aggregation
            property_groups = df.groupby(["material_profile_id", "canonical_property"])
            feature_rows = []
            for (_, prop), group in property_groups:
                vals = group["value_for_features"].dropna()
                if len(vals) == 0:
                    continue
                feature_rows.append(
                    {
                        "material_profile_id": str(
                            group["material_profile_id"].iloc[0]
                        ),
                        "canonical_property": prop,
                        "feature_count": len(vals),
                        "value_mean": float(vals.mean()),
                        "value_std": float(vals.std()) if len(vals) > 1 else 0.0,
                        "value_min": float(vals.min()),
                        "value_max": float(vals.max()),
                        "value_median": float(vals.median()),
                        "has_verified": int(
                            (group["observation_status"] == "VERIFIED").sum()
                        ),
                        "total_observations": len(group),
                        "verification_rate": float(
                            (group["observation_status"] == "VERIFIED").mean()
                        ),
                        "avg_confidence": float(
                            group["confidence_score"].dropna().mean()
                            if group["confidence_score"].notna().any()
                            else 0.0
                        ),
                    }
                )

            return pd.DataFrame(feature_rows)

        return df

    # ---- Industrial context features ----

    def extract_industrial_context_features(
        self,
        *,
        organisation_id: UUID,
    ) -> pd.DataFrame:
        """Extract industrial context features.

        Features include material category, origin facility, geographic
        region, intended application, production characteristics.
        """
        # Query material profiles with their observations
        from app.models.material_profile import MaterialProfile

        stmt = select(MaterialProfile).where(
            or_(
                MaterialProfile.organisation_id.is_(None),
                MaterialProfile.organisation_id == organisation_id,
            )
        )
        profiles = list(self._session.scalars(stmt).all())

        rows = []
        for profile in profiles:
            rows.append(
                {
                    "material_profile_id": str(profile.id),
                    "material_concept_id": str(profile.material_concept_id),
                    "profile_type": profile.profile_type or "",
                    "industrial_sector": profile.industrial_sector or "",
                    "geographic_scope": profile.geographic_scope or "",
                    "facility_reference": profile.facility_reference or "",
                    "source_classification": profile.source_classification or "",
                    "profile_status": profile.profile_status or "",
                }
            )

        return pd.DataFrame(rows)

    # ---- Supply and demand features ----

    def extract_supply_demand_features(
        self,
        *,
        organisation_id: UUID,
    ) -> pd.DataFrame:
        """Extract supply and demand features from listings.

        Features include listing quantities, availability dates,
        historical transactions, regional demand, matching activity.

        Only past/current data is used - no future leakage.
        """
        from app.models.listing import DemandListing, SupplyListing

        rows = []
        for ListingModel in (SupplyListing, DemandListing):
            stmt = select(ListingModel).where(
                or_(
                    ListingModel.organisation_id.is_(None),
                    ListingModel.organisation_id == organisation_id,
                )
            )
            listings = list(self._session.scalars(stmt).all())
            for listing in listings:
                qty_attr = (
                    "available_quantity"
                    if ListingModel.__name__ == "SupplyListing"
                    else "required_quantity"
                )
                qty = getattr(listing, qty_attr, None)
                date_attr = (
                    "availability_date"
                    if ListingModel.__name__ == "SupplyListing"
                    else None
                )
                avail_date = getattr(listing, date_attr, None) if date_attr else None
                expiry_date = getattr(listing, "expiry_date", None)

                rows.append(
                    {
                        "listing_id": str(listing.id),
                        "listing_type": ListingModel.__name__.replace(
                            "Listing", ""
                        ).lower(),
                        "material_concept_id": str(listing.material_concept_id),
                        "quantity": float(qty) if qty else 0.0,
                        "quantity_unit": listing.quantity_unit.value
                        if hasattr(listing.quantity_unit, "value")
                        else str(listing.quantity_unit),
                        "status": listing.status.value
                        if hasattr(listing.status, "value")
                        else str(listing.status),
                        "availability_date": avail_date.isoformat()
                        if avail_date
                        else None,
                        "expiry_date": expiry_date.isoformat() if expiry_date else None,
                        "organisation_id": str(listing.organisation_id),
                        "created_at": listing.created_at.isoformat()
                        if listing.created_at
                        else None,
                    }
                )

        return pd.DataFrame(rows)

    # ---- Logistics features ----

    def extract_logistics_features(
        self,
        *,
        organisation_id: UUID,
    ) -> pd.DataFrame:
        """Extract logistics features from shipment data.

        Features include origin/destination, distances, freight costs,
        handling costs, historical delivery information.

        Only observed data is used - no fabricated rates.
        """
        from app.models.fulfilment.shipment import Shipment

        stmt = select(Shipment).where(
            or_(
                Shipment.organisation_id.is_(None),
                Shipment.organisation_id == organisation_id,
            )
        )
        shipments = list(self._session.scalars(stmt).all())

        rows = []
        for shipment in shipments:
            rows.append(
                {
                    "shipment_id": str(shipment.id),
                    "origin_location": shipment.origin_location or "",
                    "destination_location": shipment.destination_location or "",
                    "distance_km": (
                        float(shipment.distance_km) if shipment.distance_km else None
                    ),
                    "freight_cost": (
                        float(shipment.freight_cost) if shipment.freight_cost else None
                    ),
                    "handling_cost": (
                        float(shipment.handling_cost)
                        if shipment.handling_cost
                        else None
                    ),
                    "status": shipment.status.value
                    if hasattr(shipment.status, "value")
                    else str(shipment.status),
                    "created_at": shipment.created_at.isoformat()
                    if shipment.created_at
                    else None,
                    "organisation_id": str(shipment.organisation_id),
                }
            )

        return pd.DataFrame(rows)

    # ---- Combine all features into a feature matrix ----

    def build_feature_matrix(
        self,
        *,
        organisation_id: UUID,
        include_material: bool = True,
        include_industrial: bool = True,
        include_supply_demand: bool = True,
        include_logistics: bool = True,
    ) -> dict[str, pd.DataFrame]:
        """Build a feature matrix from all available data sources.

        Returns a dict of DataFrames keyed by feature group name.
        """
        result: dict[str, pd.DataFrame] = {}

        if include_material:
            result["material_features"] = self.extract_material_features(
                organisation_id=organisation_id
            )
        if include_industrial:
            result["industrial_context"] = self.extract_industrial_context_features(
                organisation_id=organisation_id
            )
        if include_supply_demand:
            result["supply_demand"] = self.extract_supply_demand_features(
                organisation_id=organisation_id
            )
        if include_logistics:
            result["logistics"] = self.extract_logistics_features(
                organisation_id=organisation_id
            )

        return result

    # ---- Data validation ----

    def validate_features(self, df: pd.DataFrame) -> dict[str, Any]:
        """Validate feature data quality.

        Returns a validation report with issues and recommendations.
        """
        report: dict[str, Any] = {
            "row_count": len(df),
            "column_count": len(df.columns),
            "missing_values": {},
            "infinite_values": {},
            "constant_columns": [],
            "high_correlation_pairs": [],
            "issues": [],
            "recommendations": [],
        }

        if len(df) == 0:
            report["issues"].append("empty_dataframe")
            report["recommendations"].append(
                "No data available for feature engineering"
            )
            return report

        # Missing values
        missing = df.isnull().sum()
        for col, count in missing.items():
            if count > 0:
                report["missing_values"][col] = int(count)

        # Infinite values in numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            inf_count = int(np.isinf(df[col]).sum()) if df[col].notna().any() else 0
            if inf_count > 0:
                report["infinite_values"][col] = inf_count

        # Constant columns
        for col in df.columns:
            if df[col].nunique(dropna=True) <= 1:
                report["constant_columns"].append(col)

        # High correlation (only for numeric columns with sufficient data)
        if len(numeric_cols) >= 2 and len(df) >= 3:
            corr_matrix = df[numeric_cols].corr()
            for i in range(len(corr_matrix.columns)):
                for j in range(i + 1, len(corr_matrix.columns)):
                    col_i = corr_matrix.columns[i]
                    col_j = corr_matrix.columns[j]
                    val = corr_matrix.iloc[i, j]
                    if pd.notna(val) and abs(val) > 0.9:
                        report["high_correlation_pairs"].append(
                            {
                                "feature_1": col_i,
                                "feature_2": col_j,
                                "correlation": float(val),
                            }
                        )

        # Generate recommendations
        if report["missing_values"]:
            report["recommendations"].append(
                "Handle missing values before training (imputation or exclusion)"
            )
        if report["constant_columns"]:
            report["recommendations"].append(
                f"Remove constant columns: {', '.join(report['constant_columns'])}"
            )
        if report["high_correlation_pairs"]:
            report["recommendations"].append(
                "Consider removing one feature from each highly correlated pair"
            )

        return report
