"""Repository for compliance findings.

Findings are scoped to their parent assessment's organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.modules.policy.models.compliance_assessment import ComplianceAssessment
from app.modules.policy.models.compliance_finding import ComplianceFinding


class ComplianceFindingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        finding_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> ComplianceFinding | None:
        stmt = (
            select(ComplianceFinding)
            .join(ComplianceFinding.assessment)
            .where(
                ComplianceFinding.id == finding_id,
                # type: ignore[attr-defined]
                ComplianceAssessment.organisation_id == organisation_id,
            )
        )
        return self._session.scalars(stmt).first()

    def list_by_assessment(
        self,
        assessment_id: uuid.UUID,
        organisation_id: uuid.UUID,
        applicability_result: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ComplianceFinding]:
        stmt = (
            select(ComplianceFinding)
            .options(
                selectinload(ComplianceFinding.evidence),
                joinedload(ComplianceFinding.obligation),
                joinedload(ComplianceFinding.clause),
            )
            .where(ComplianceFinding.assessment_id == assessment_id)
        )
        if applicability_result is not None:
            stmt = stmt.where(
                ComplianceFinding.applicability_result == applicability_result
            )
        if status is not None:
            stmt = stmt.where(ComplianceFinding.status == status)
        stmt = (
            stmt.order_by(ComplianceFinding.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count_by_assessment(
        self,
        assessment_id: uuid.UUID,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ComplianceFinding.id)).where(
            ComplianceFinding.assessment_id == assessment_id
        )
        for column, value in filters.items():
            if hasattr(ComplianceFinding, column) and value is not None:
                stmt = stmt.where(getattr(ComplianceFinding, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, finding: ComplianceFinding) -> ComplianceFinding:
        self._session.add(finding)
        self._session.flush()
        return finding

    def delete(self, finding: ComplianceFinding) -> None:
        self._session.delete(finding)
        self._session.flush()
