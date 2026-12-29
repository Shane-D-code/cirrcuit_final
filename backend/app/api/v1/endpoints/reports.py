"""Assessment report endpoints.

Reports are generated from real suitability assessment records and stored for
reproducible retrieval. Nothing is ever generated from hardcoded values.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status
from fastapi.responses import StreamingResponse

from app.api.dependencies import CurrentUser, DbSession
from app.modules.reporting.services import ReportService
from app.schemas.report import (
    AssessmentReportCreate,
    AssessmentReportListResponse,
    AssessmentReportRead,
    AssessmentReportUpdate,
    AssessmentSnapshotCreate,
    AssessmentSnapshotListResponse,
    AssessmentSnapshotRead,
    serialize_report,
    serialize_snapshot,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "",
    response_model=AssessmentReportRead,
    status_code=status.HTTP_201_CREATED,
    summary="Generate an assessment report PDF",
)
def generate_report(
    payload: AssessmentReportCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> AssessmentReportRead:
    service = ReportService(session)
    report = service.generate_report(
        material_profile_id=payload.material_profile_id,
        application_id=payload.application_id,
        current_user=current_user,
        title=payload.title,
    )
    return serialize_report(report)


@router.get(
    "",
    response_model=AssessmentReportListResponse,
    summary="List assessment reports for the caller's organisation",
)
def list_reports(
    current_user: CurrentUser,
    session: DbSession,
    material_profile_id: Annotated[uuid.UUID | None, Query()] = None,
    application_id: Annotated[uuid.UUID | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AssessmentReportListResponse:
    service = ReportService(session)
    offset = (page - 1) * page_size
    items = service.list_reports(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        application_id=application_id,
        status=status,
        limit=page_size,
        offset=offset,
    )
    total = service.count_reports(
        organisation_id=current_user.organisation_id,
        material_profile_id=material_profile_id,
        application_id=application_id,
        status=status,
    )
    return AssessmentReportListResponse(
        items=[serialize_report(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.get(
    "/{report_id}",
    response_model=AssessmentReportRead,
    summary="Get an assessment report by ID",
)
def get_report(
    report_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> AssessmentReportRead:
    service = ReportService(session)
    report = service.get_report(report_id, current_user.organisation_id)
    return serialize_report(report)


@router.patch(
    "/{report_id}",
    response_model=AssessmentReportRead,
    summary="Update an assessment report (title only)",
)
def update_report(
    report_id: uuid.UUID,
    payload: AssessmentReportUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> AssessmentReportRead:
    service = ReportService(session)
    report = service.get_report(report_id, current_user.organisation_id)
    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates and updates["title"] is not None:
        report.title = updates["title"]
    report = service._repo.update(report)
    return serialize_report(report)


@router.get(
    "/{report_id}/download",
    summary="Download the assessment report PDF",
)
def download_report(
    report_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> StreamingResponse:
    service = ReportService(session)
    content, filename = service.get_report_pdf(report_id, current_user.organisation_id)

    def iterator():
        try:
            for i in range(0, len(content), 64 * 1024):
                yield content[i : i + 64 * 1024]
        finally:
            pass

    return StreamingResponse(
        iterator(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


# ── Assessment snapshot endpoints ───────────────────────────────────────────


@router.post(
    "/snapshots",
    response_model=AssessmentSnapshotRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an immutable point-in-time snapshot of a suitability assessment",
)
def create_snapshot(
    payload: AssessmentSnapshotCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> AssessmentSnapshotRead:
    service = ReportService(session)
    snapshot = service.create_snapshot(
        suitability_assessment_id=payload.suitability_assessment_id,
        snapshot_name=payload.snapshot_name,
        current_user=current_user,
    )
    return serialize_snapshot(snapshot)


@router.get(
    "/snapshots",
    response_model=AssessmentSnapshotListResponse,
    summary="List assessment snapshots for the caller's organisation",
)
def list_snapshots(
    current_user: CurrentUser,
    session: DbSession,
    suitability_assessment_id: Annotated[uuid.UUID | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AssessmentSnapshotListResponse:
    service = ReportService(session)
    offset = (page - 1) * page_size
    snapshots = service.list_snapshots(
        organisation_id=current_user.organisation_id,
        suitability_assessment_id=suitability_assessment_id,
        limit=page_size,
    )
    # Apply offset manually since the service doesn't paginate.
    paginated = snapshots[offset : offset + page_size]
    total = len(snapshots)
    return AssessmentSnapshotListResponse(
        items=[serialize_snapshot(s) for s in paginated],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.get(
    "/snapshots/{snapshot_id}",
    response_model=AssessmentSnapshotRead,
    summary="Get an assessment snapshot by ID",
)
def get_snapshot(
    snapshot_id: uuid.UUID,
    current_user: CurrentUser,
    session: DbSession,
) -> AssessmentSnapshotRead:
    service = ReportService(session)
    snapshot = service.get_snapshot(snapshot_id, current_user.organisation_id)
    return serialize_snapshot(snapshot)


__all__ = ["router"]
