"""Pydantic schemas for assessment reporting.

Reports are generated from real suitability assessment records and preserve the
exact inputs and rule versions used so they remain reproducible.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


REPORT_STATUSES = ("PENDING", "GENERATED", "FAILED")


class AssessmentReportBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    material_profile_id: UUID
    application_id: UUID
    title: str | None = Field(default=None, min_length=1, max_length=255)


class AssessmentReportCreate(AssessmentReportBase):
    """Schema for requesting a report generation.

    ``title`` is optional; when omitted the report is titled from the material
    profile and application.
    """


class AssessmentReportUpdate(BaseModel):
    """Schema for updating a report (title only)."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)


class AssessmentReportRead(BaseModel):
    id: str
    material_profile_id: str
    application_id: str
    suitability_assessment_id: str | None
    organisation_id: str
    report_version: int
    title: str
    status: str
    storage_key: str | None
    sha256_checksum: str | None
    input_snapshot: Any | None = None
    generated_at: str | None
    generated_by_user_id: str | None
    created_at: str
    updated_at: str


class AssessmentReportListResponse(BaseModel):
    items: list[AssessmentReportRead]
    total: int
    page: int
    page_size: int
    total_pages: int


def serialize_report(report: Any) -> AssessmentReportRead:
    return AssessmentReportRead(
        id=str(report.id),
        material_profile_id=str(report.material_profile_id),
        application_id=str(report.application_id),
        suitability_assessment_id=(
            str(report.suitability_assessment_id)
            if report.suitability_assessment_id
            else None
        ),
        organisation_id=str(report.organisation_id),
        report_version=report.report_version,
        title=report.title,
        status=report.status,
        storage_key=report.storage_key,
        sha256_checksum=report.sha256_checksum,
        input_snapshot=report.input_snapshot,
        generated_at=_iso(report.generated_at),
        generated_by_user_id=(
            str(report.generated_by_user_id) if report.generated_by_user_id else None
        ),
        created_at=_iso(report.created_at) or "",
        updated_at=_iso(report.updated_at) or "",
    )


# ── Assessment snapshot schemas ─────────────────────────────────────────────


class AssessmentSnapshotCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suitability_assessment_id: UUID
    snapshot_name: str = Field(min_length=1, max_length=255)


class AssessmentSnapshotRead(BaseModel):
    id: str
    suitability_assessment_id: str
    organisation_id: str
    snapshot_name: str
    snapshot_version: int
    snapshot_data: Any | None = None
    created_by_user_id: str | None
    created_at: str
    updated_at: str


class AssessmentSnapshotListResponse(BaseModel):
    items: list[AssessmentSnapshotRead]
    total: int
    page: int
    page_size: int
    total_pages: int


def serialize_snapshot(snapshot: Any) -> AssessmentSnapshotRead:
    return AssessmentSnapshotRead(
        id=str(snapshot.id),
        suitability_assessment_id=str(snapshot.suitability_assessment_id),
        organisation_id=str(snapshot.organisation_id),
        snapshot_name=snapshot.snapshot_name,
        snapshot_version=snapshot.snapshot_version,
        snapshot_data=snapshot.snapshot_data,
        created_by_user_id=(
            str(snapshot.created_by_user_id) if snapshot.created_by_user_id else None
        ),
        created_at=_iso(snapshot.created_at) or "",
        updated_at=_iso(snapshot.updated_at) or "",
    )
