"""Dataset and model management endpoints (Phase 9A)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.modules.ml_intelligence.services.dataset_service import DatasetService
from app.modules.ml_intelligence.services.feature_service import FeatureService

router = APIRouter(prefix="/ml-intelligence", tags=["ml-intelligence"])


def _dataset_service(session: DbSession) -> DatasetService:
    return DatasetService(session)


def _serialize_dataset(dataset: Any) -> dict[str, Any]:
    return {
        "id": str(dataset.id),
        "name": dataset.dataset_name,
        "dataset_name": dataset.dataset_name,
        "version": dataset.version,
        "description": dataset.description,
        "task_definition": dataset.task_definition,
        "record_count": dataset.row_count,
        "quality_notes": dataset.quality_notes,
        "legal_reviewed": dataset.legal_reviewed,
        "created_at": dataset.created_at.isoformat() if dataset.created_at else None,
    }


def _feature_service(session: DbSession) -> FeatureService:
    ds = DatasetService(session)
    return FeatureService(session, ds)


# ── Dataset endpoints ───────────────────────────────────────────────────


@router.post(
    "/datasets/extract",
    status_code=status.HTTP_201_CREATED,
    summary="Extract a versioned dataset from material observations",
)
def extract_dataset(
    *,
    current_user: CurrentUser,
    session: DbSession,
    dataset_name: str,
    version: str,
    material_profile_id: UUID | None = None,
    observation_status: str = "VERIFIED",
    description: str | None = None,
    task_definition: str | None = None,
) -> Any:
    service = _dataset_service(session)
    dataset = service.extract_observation_dataset(
        current_user_org_id=current_user.organisation_id,
        dataset_name=dataset_name,
        version=version,
        material_profile_id=material_profile_id,
        observation_status=observation_status,
        description=description,
        task_definition=task_definition,
    )
    return _serialize_dataset(dataset)


@router.get(
    "/datasets",
    summary="List dataset versions",
)
def list_datasets(
    *,
    current_user: CurrentUser,
    session: DbSession,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Any:
    service = _dataset_service(session)
    datasets = service.list_datasets(
        organisation_id=current_user.organisation_id,
        limit=limit,
        offset=offset,
    )
    return [_serialize_dataset(d) for d in datasets]


# ── Model registry endpoints ────────────────────────────────────────────


@router.post(
    "/models",
    status_code=status.HTTP_201_CREATED,
    summary="Register an ML model",
)
def register_model(
    *,
    current_user: CurrentUser,
    session: DbSession,
    model_name: str,
    model_version: str,
    model_type: str,
    description: str | None = None,
    dataset_version_id: UUID | None = None,
    artefact_hash: str | None = None,
    artefact_path: str | None = None,
    known_limitations: str | None = None,
) -> Any:
    service = _dataset_service(session)
    return service.register_model(
        current_user_org_id=current_user.organisation_id,
        model_name=model_name,
        model_version=model_version,
        model_type=model_type,
        description=description,
        dataset_version_id=dataset_version_id,
        artefact_hash=artefact_hash,
        artefact_path=artefact_path,
        known_limitations=known_limitations,
    )



# ── Feature engineering endpoints ───────────────────────────────────────


@router.post(
    "/features/extract",
    summary="Extract material features for ML",
)
def extract_features(
    *,
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: UUID | None = None,
) -> Any:
    fs = _feature_service(session)
    df = fs.extract_material_features(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
    )
    records = df.astype(object).where(df.notna(), None).to_dict(orient="records")
    return {"row_count": len(records), "columns": list(df.columns), "rows": records}


@router.post(
    "/features/validate",
    summary="Validate feature data quality",
)
def validate_features(
    *,
    current_user: CurrentUser,
    session: DbSession,
    include_material: bool = True,
    include_industrial: bool = True,
    include_supply_demand: bool = True,
    include_logistics: bool = True,
) -> Any:
    fs = _feature_service(session)
    matrices = fs.build_feature_matrix(
        organisation_id=current_user.organisation_id,
        include_material=include_material,
        include_industrial=include_industrial,
        include_supply_demand=include_supply_demand,
        include_logistics=include_logistics,
    )
    results: dict[str, Any] = {}
    for name, df in matrices.items():
        results[name] = fs.validate_features(df)
    return results
