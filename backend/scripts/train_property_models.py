"""Train property regressors on the public reference tenant.

The train/test split groups every profile from a Source_No into one side of the
holdout so observations from the same paper cannot appear in both sets.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import pandas as pd  # noqa: E402
from sqlalchemy import select  # noqa: E402

import app.models  # noqa: F401,E402
import app.modules.knowledge_graph.models  # noqa: F401,E402
from app.db.session import SessionLocal  # noqa: E402
from app.db.tenant import clear_tenant_context  # noqa: E402
from app.models.material_profile import MaterialProfile  # noqa: E402
from app.modules.ml_intelligence.services.dataset_service import DatasetService  # noqa: E402
from app.modules.ml_intelligence.services.feature_service import FeatureService  # noqa: E402
from app.modules.ml_intelligence.services.open_dataset_ingestion import (  # noqa: E402
    OpenDatasetIngestionService,
)
from app.modules.ml_intelligence.services.property_prediction_service import (  # noqa: E402
    PropertyPredictionService,
)

SOURCE_FILE = REPO_ROOT / "datasets/eaf_slag/EAF_SLAG_DATABASE_Slag_Database.csv"
TARGETS = ("CaO_pct", "SiO2_pct", "Al2O3_pct")


def _source_mapping(session, organisation_id):
    source_df = pd.read_csv(SOURCE_FILE, sep=None, engine="python", encoding="utf-8-sig")
    by_profile_name = {
        str(row.Slag_ID): f"Source_No:{row.Source_No}"
        for row in source_df[["Slag_ID", "Source_No"]].itertuples(index=False)
        if pd.notna(row.Source_No)
    }
    profiles = session.scalars(
        select(MaterialProfile).where(
            MaterialProfile.organisation_id == organisation_id,
            MaterialProfile.profile_name.in_(list(by_profile_name)),
        )
    ).all()
    mapping = {
        str(profile.id): by_profile_name[profile.profile_name]
        for profile in profiles
        if profile.profile_name in by_profile_name
    }
    return source_df, mapping


def _oxide_closure_report(source_df: pd.DataFrame) -> dict[str, object]:
    columns = ["CaO_pct", "SiO2_pct", "Al2O3_pct"]
    complete = source_df[columns].apply(pd.to_numeric, errors="coerce").dropna()
    total = complete.sum(axis=1)
    printed = pd.to_numeric(source_df["Oxide_total_printed_pct"], errors="coerce").dropna()
    return {
        "complete_three_oxide_samples": int(len(complete)),
        "three_oxide_sum_mean": float(total.mean()) if len(total) else None,
        "three_oxide_sum_min": float(total.min()) if len(total) else None,
        "three_oxide_sum_max": float(total.max()) if len(total) else None,
        "three_oxide_sum_within_5_of_100": int((total.sub(100).abs() <= 5).sum()),
        "published_total_samples": int(len(printed)),
        "published_total_min": float(printed.min()) if len(printed) else None,
        "published_total_max": float(printed.max()) if len(printed) else None,
        "published_total_within_5_of_100": int((printed.sub(100).abs() <= 5).sum()),
        "three_oxide_correlations": complete.corr().round(4).to_dict(),
    }


def main() -> int:
    session = SessionLocal()
    try:
        ingestion = OpenDatasetIngestionService(session)
        ingestion._set_reference_tenant()
        organisation_id = ingestion._reference_org_id()
        source_df, source_paper_by_profile = _source_mapping(session, organisation_id)

        dataset_service = DatasetService(session)
        feature_service = FeatureService(session, dataset_service)
        predictor = PropertyPredictionService(session, dataset_service, feature_service)

        results = {}
        for target in TARGETS:
            result = predictor.train_property_predictor(
                organisation_id=organisation_id,
                target_property=target,
                source_paper_by_profile=source_paper_by_profile,
                global_reference_model=True,
            )
            results[target] = {
                "model_id": result["model_id"],
                "model_version": result["model_version"],
                "train_samples": result["train_samples"],
                "test_samples": result["test_samples"],
                "train_sources": result["train_sources"],
                "test_sources": result["test_sources"],
                "source_group_overlap": result["source_group_overlap"],
                "split_strategy": result["split_strategy"],
                "metrics": result["metrics"],
                "beats_baseline": result["beats_baseline"],
                "registered": result["model_id"] is not None,
                "acceptance_rule": "15/15 grouped holdouts beat mean baseline and average R2 > 0",
                "warning": result["warning"],
            }
        print(
            json.dumps(
                {
                    "organisation_id": str(organisation_id),
                    "source_papers": int(source_df["Source_No"].nunique()),
                    "profiles_mapped_to_source_papers": len(source_paper_by_profile),
                    "models": results,
                    "oxide_closure_check": _oxide_closure_report(source_df),
                    "feature_provenance": "verified observations from the reference organisation",
                },
                indent=2,
                default=str,
            )
        )
        return 0
    except Exception as exc:
        print(f"PROPERTY MODEL TRAINING BLOCKED: {type(exc).__name__}: {exc}")
        return 1
    finally:
        clear_tenant_context(session)
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
