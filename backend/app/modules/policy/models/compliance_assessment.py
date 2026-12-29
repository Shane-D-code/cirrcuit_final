"""Compliance assessment model.

An immutable compliance assessment snapshot. Every assessment preserves the
organisation and facility context, material and application context,
applicable and non-applicable obligations (with explanations), missing
evidence, failed requirements, evidence references, source / clause /
obligation / rule versions, assessment engine version, timestamp and decision
explanation.

Assessments are never overwritten; reassessment creates a new snapshot.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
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

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.models.user import User
    from app.modules.knowledge_graph.models.facility import Facility
    from app.modules.policy.models.compliance_finding import ComplianceFinding
    from app.modules.policy.models.compliance_review import ComplianceReview
    from app.modules.policy.models.jurisdiction import Jurisdiction
    from app.modules.policy.models.material_category import MaterialCategory


class ComplianceAssessment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An immutable compliance assessment snapshot."""

    __tablename__ = "compliance_assessments"
    __table_args__ = (
        CheckConstraint(
            "status IN "
            "('NOT_ASSESSED','EVIDENCE_REQUIRED','UNDER_REVIEW',"
            "'REQUIREMENTS_SATISFIED','REQUIREMENTS_NOT_SATISFIED',"
            "'INDETERMINATE','EXPIRED','SUPERSEDED')",
            name="ck_compliance_assessments_status_valid",
        ),
        CheckConstraint(
            "length(trim(assessment_id)) > 0",
            name="ck_compliance_assessments_assessment_id_not_blank",
        ),
        Index("ix_compliance_assessments_organisation_id", "organisation_id"),
        Index("ix_compliance_assessments_facility_id", "facility_id"),
        Index("ix_compliance_assessments_assessment_id", "assessment_id"),
        Index("ix_compliance_assessments_status", "status"),
        Index("ix_compliance_assessments_org_status", "organisation_id", "status"),
        Index("ix_compliance_assessments_material_category", "material_category_id"),
        Index("ix_compliance_assessments_jurisdiction", "geographic_jurisdiction_id"),
        Index("ix_compliance_assessments_assessed_at", "assessed_at"),
        Index(
            "uq_compliance_assessments_assessment_id_org",
            "assessment_id",
            "organisation_id",
            unique=True,
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    facility_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    assessment_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    material_category_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    intended_application: Mapped[str | None] = mapped_column(String(255), nullable=True)
    geographic_jurisdiction_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("jurisdictions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    assessment_engine_version: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'1.0.0'")
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'NOT_ASSESSED'"), index=True
    )
    applicable_obligation_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    non_applicable_obligation_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    non_applicable_explanations: Mapped[dict[str, str]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    missing_evidence_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    failed_requirement_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    evidence_reference_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    source_version_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    clause_version_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    obligation_version_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    rule_version_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    decision_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    assessed_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    organisation: Mapped[Organisation] = relationship()
    facility: Mapped[Facility | None] = relationship()
    material_category: Mapped[MaterialCategory | None] = relationship()
    geographic_jurisdiction: Mapped[Jurisdiction | None] = relationship()
    assessed_by: Mapped[User | None] = relationship()
    findings: Mapped[list[ComplianceFinding]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    reviews: Mapped[list[ComplianceReview]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )

    @property
    def is_terminal(self) -> bool:
        return self.status in (
            "REQUIREMENTS_SATISFIED",
            "REQUIREMENTS_NOT_SATISFIED",
            "EXPIRED",
            "SUPERSEDED",
        )

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ComplianceAssessment {self.assessment_id} status={self.status}>"
