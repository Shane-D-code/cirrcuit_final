"""Repository for compliance assessments.

Organisation-scoped: assessments are visible only to their owning organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.modules.policy.models.compliance_assessment import ComplianceAssessment


class ComplianceAssessmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        assessment_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> ComplianceAssessment | None:
        stmt = (
            select(ComplianceAssessment)
            .where(
                ComplianceAssessment.id == assessment_id,
                ComplianceAssessment.organisation_id == organisation_id,
            )
            .options(
                selectinload(ComplianceAssessment.findings),
                joinedload(ComplianceAssessment.facility),
                joinedload(ComplianceAssessment.material_category),
                joinedload(ComplianceAssessment.geographic_jurisdiction),
            )
        )
        return self._session.scalars(stmt).first()

    def get_by_assessment_id(
        self,
        assessment_id: str,
        organisation_id: uuid.UUID,
    ) -> ComplianceAssessment | None:
        stmt = (
            select(ComplianceAssessment)
            .where(
                ComplianceAssessment.assessment_id == assessment_id,
                ComplianceAssessment.organisation_id == organisation_id,
            )
            .options(selectinload(ComplianceAssessment.findings))
        )
        return self._session.scalars(stmt).first()

    def list(
        self,
        organisation_id: uuid.UUID,
        facility_id: uuid.UUID | None = None,
        material_category_id: uuid.UUID | None = None,
        status: str | None = None,
        jurisdiction_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ComplianceAssessment]:
        stmt = (
            select(ComplianceAssessment)
            .options(
                selectinload(ComplianceAssessment.findings),
                joinedload(ComplianceAssessment.facility),
                joinedload(ComplianceAssessment.material_category),
                joinedload(ComplianceAssessment.geographic_jurisdiction),
            )
            .where(ComplianceAssessment.organisation_id == organisation_id)
        )
        if facility_id is not None:
            stmt = stmt.where(ComplianceAssessment.facility_id == facility_id)
        if material_category_id is not None:
            stmt = stmt.where(
                ComplianceAssessment.material_category_id == material_category_id
            )
        if status is not None:
            stmt = stmt.where(ComplianceAssessment.status == status)
        if jurisdiction_id is not None:
            stmt = stmt.where(
                ComplianceAssessment.geographic_jurisdiction_id == jurisdiction_id
            )
        stmt = (
            stmt.order_by(ComplianceAssessment.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ComplianceAssessment.id)).where(
            ComplianceAssessment.organisation_id == organisation_id
        )
        for column, value in filters.items():
            if hasattr(ComplianceAssessment, column) and value is not None:
                stmt = stmt.where(getattr(ComplianceAssessment, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, assessment: ComplianceAssessment) -> ComplianceAssessment:
        self._session.add(assessment)
        self._session.flush()
        return assessment

    def delete(self, assessment: ComplianceAssessment) -> None:
        self._session.delete(assessment)
        self._session.flush()
