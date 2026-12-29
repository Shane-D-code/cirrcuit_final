"""Repository for compliance evidence.

Evidence records are scoped to their parent finding's assessment organisation.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.modules.policy.models.compliance_evidence import ComplianceEvidence


class ComplianceEvidenceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        evidence_id: uuid.UUID,
        organisation_id: uuid.UUID,
    ) -> ComplianceEvidence | None:
        stmt = (
            select(ComplianceEvidence)
            .join(ComplianceEvidence.finding)
            .join(ComplianceEvidence.finding.property.mapper.class_.assessment)
            .where(
                ComplianceEvidence.id == evidence_id,
            )
        )
        return self._session.scalars(stmt).first()

    def list_by_finding(
        self,
        finding_id: uuid.UUID,
        verification_state: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ComplianceEvidence]:
        stmt = (
            select(ComplianceEvidence)
            .options(joinedload(ComplianceEvidence.evidence_record))
            .where(ComplianceEvidence.finding_id == finding_id)
        )
        if verification_state is not None:
            stmt = stmt.where(
                ComplianceEvidence.verification_state == verification_state
            )
        stmt = (
            stmt.order_by(ComplianceEvidence.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count_by_finding(
        self,
        finding_id: uuid.UUID,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ComplianceEvidence.id)).where(
            ComplianceEvidence.finding_id == finding_id
        )
        for column, value in filters.items():
            if hasattr(ComplianceEvidence, column) and value is not None:
                stmt = stmt.where(getattr(ComplianceEvidence, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, evidence: ComplianceEvidence) -> ComplianceEvidence:
        self._session.add(evidence)
        self._session.flush()
        return evidence

    def delete(self, evidence: ComplianceEvidence) -> None:
        self._session.delete(evidence)
        self._session.flush()
