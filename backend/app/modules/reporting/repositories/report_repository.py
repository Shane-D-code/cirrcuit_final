"""Repository for assessment reports.

All reads are organisation-scoped: reports are visible only to their owning
organisation. The organisation is derived from the caller, never from client
input.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.report import AssessmentReport


class ReportRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        report_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> AssessmentReport | None:
        report = self._session.get(AssessmentReport, report_id)
        if report is None:
            return None
        if report.organisation_id != organisation_id:
            return None
        return report

    def list(
        self,
        organisation_id: uuid.UUID,
        material_profile_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AssessmentReport]:
        stmt = select(AssessmentReport).where(
            AssessmentReport.organisation_id == organisation_id
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                AssessmentReport.material_profile_id == material_profile_id
            )
        if application_id is not None:
            stmt = stmt.where(AssessmentReport.application_id == application_id)
        if status is not None:
            stmt = stmt.where(AssessmentReport.status == status)
        stmt = (
            stmt.order_by(AssessmentReport.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID,
        material_profile_id: uuid.UUID | None = None,
        application_id: uuid.UUID | None = None,
        status: str | None = None,
    ) -> int:
        stmt = select(AssessmentReport).where(
            AssessmentReport.organisation_id == organisation_id
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                AssessmentReport.material_profile_id == material_profile_id
            )
        if application_id is not None:
            stmt = stmt.where(AssessmentReport.application_id == application_id)
        if status is not None:
            stmt = stmt.where(AssessmentReport.status == status)
        return len(list(self._session.scalars(stmt).all()))

    def create(self, report: AssessmentReport) -> AssessmentReport:
        self._session.add(report)
        self._session.flush()
        return report

    def update(self, report: AssessmentReport) -> AssessmentReport:
        self._session.flush()
        return report

    def delete(self, report: AssessmentReport) -> None:
        self._session.delete(report)
        self._session.flush()
