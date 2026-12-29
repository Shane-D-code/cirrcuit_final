"""Compliance finding model.

A per-obligation finding within a compliance assessment, recording the
applicability result, required and submitted evidence, verification state and
failure reason. Each finding is traceable to its obligation, clause and
source versions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.policy.models.compliance_assessment import ComplianceAssessment
from app.modules.policy.models.compliance_evidence import ComplianceEvidence

if TYPE_CHECKING:
    from app.modules.policy.models.policy_clause import PolicyClause
    from app.modules.policy.models.policy_clause_version import PolicyClauseVersion
    from app.modules.policy.models.policy_document import PolicyDocument
    from app.modules.policy.models.policy_document_version import (
        PolicyDocumentVersion,
    )
    from app.modules.policy.models.policy_obligation import PolicyObligation
    from app.modules.policy.models.policy_obligation_version import (
        PolicyObligationVersion,
    )


class ComplianceFinding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single finding within a compliance assessment."""

    __tablename__ = "compliance_findings"
    __table_args__ = (
        CheckConstraint(
            "applicability_result IN ('APPLICABLE','NOT_APPLICABLE','INDETERMINATE')",
            name="ck_compliance_findings_applicability_result_valid",
        ),
        CheckConstraint(
            "verification_state IN ('unverified','verified')",
            name="ck_compliance_findings_verification_state_valid",
        ),
        CheckConstraint(
            "status IN "
            "('NOT_ASSESSED','EVIDENCE_REQUIRED','UNDER_REVIEW',"
            "'REQUIREMENTS_SATISFIED','REQUIREMENTS_NOT_SATISFIED','INDETERMINATE')",
            name="ck_compliance_findings_status_valid",
        ),
        Index("ix_compliance_findings_assessment_id", "assessment_id"),
        Index("ix_compliance_findings_obligation_id", "obligation_id"),
        Index("ix_compliance_findings_status", "status"),
        Index("ix_compliance_findings_applicability_result", "applicability_result"),
    )

    assessment_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    obligation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_obligations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    obligation_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_obligation_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    clause_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_clauses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    clause_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_clause_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_document_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_document_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_document_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    applicability_result: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )
    applicability_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_evidence_type_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    submitted_evidence_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    verification_state: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'NOT_ASSESSED'"), index=True
    )
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    assessment: Mapped[ComplianceAssessment] = relationship(back_populates="findings")
    obligation: Mapped[PolicyObligation] = relationship()
    obligation_version: Mapped[PolicyObligationVersion | None] = relationship()
    clause: Mapped[PolicyClause | None] = relationship()
    clause_version: Mapped[PolicyClauseVersion | None] = relationship()
    source_document: Mapped[PolicyDocument | None] = relationship()
    source_document_version: Mapped[PolicyDocumentVersion | None] = relationship()
    evidence: Mapped[list[ComplianceEvidence]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ComplianceFinding obligation={self.obligation_id} result={self.applicability_result}>"
