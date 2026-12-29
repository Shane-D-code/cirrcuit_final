"""Compliance evidence model.

Links a compliance finding to an evidence record (from the existing
ingestion evidence management system), tracking verification state
(uploaded / reviewed / verified / expired / rejected), expiry and rejection
reason. An uploaded document is not automatically valid evidence.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.modules.ingestion.models.extraction import EvidenceRecord
    from app.modules.policy.models.compliance_finding import ComplianceFinding


class ComplianceEvidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Evidence supporting (or refuting) a compliance finding."""

    __tablename__ = "compliance_evidence"
    __table_args__ = (
        CheckConstraint(
            "verification_state IN "
            "('uploaded','reviewed','verified','expired','rejected')",
            name="ck_compliance_evidence_verification_state_valid",
        ),
        Index("ix_compliance_evidence_finding_id", "finding_id"),
        Index("ix_compliance_evidence_evidence_record_id", "evidence_record_id"),
        Index("ix_compliance_evidence_verification_state", "verification_state"),
        Index("ix_compliance_evidence_expiry_date", "expiry_date"),
    )

    finding_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_findings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    evidence_record_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("evidence_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    verification_state: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'uploaded'")
    )
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    finding: Mapped[ComplianceFinding] = relationship(back_populates="evidence")
    evidence_record: Mapped[EvidenceRecord | None] = relationship()
    verified_by: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ComplianceEvidence finding={self.finding_id} state={self.verification_state}>"
