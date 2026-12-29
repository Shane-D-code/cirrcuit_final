"""Policy obligation model.

A structured regulatory obligation derived from a verified policy clause.
Obligations are not created automatically for every extracted clause; only
an approved extraction of a verified clause can support an authoritative
obligation. Every obligation is traceable to its source clause, document,
version and authority.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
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
    from app.modules.policy.models.applicability_rule import ApplicabilityRule
    from app.modules.policy.models.industrial_activity import IndustrialActivity
    from app.modules.policy.models.jurisdiction import Jurisdiction
    from app.modules.policy.models.material_category import MaterialCategory
    from app.modules.policy.models.policy_clause import PolicyClause
    from app.modules.policy.models.policy_document import PolicyDocument
    from app.modules.policy.models.policy_document_version import (
        PolicyDocumentVersion,
    )
    from app.modules.policy.models.policy_obligation_review import (
        PolicyObligationReview,
    )
    from app.modules.policy.models.policy_obligation_version import (
        PolicyObligationVersion,
    )
    from app.modules.policy.models.regulatory_authority import RegulatoryAuthority
    from app.modules.policy.models.regulatory_entity_type import (
        RegulatoryEntityType,
    )


class PolicyObligation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single regulatory obligation with full provenance and lifecycle."""

    __tablename__ = "policy_obligations"
    __table_args__ = (
        CheckConstraint(
            "obligation_category IN "
            "('STORAGE','DISPOSAL','TRANSPORT','REPORTING','PERMIT',"
            "'MONITORING','RECORD_KEEPING','TRAINING','OTHER')",
            name="ck_policy_obligations_category_valid",
        ),
        CheckConstraint(
            "severity_classification IN ('CRITICAL','HIGH','MEDIUM','LOW')",
            name="ck_policy_obligations_severity_valid",
        ),
        CheckConstraint(
            "verification_state IN ('unverified','verified')",
            name="ck_policy_obligations_verification_state_valid",
        ),
        CheckConstraint(
            "approval_state IN "
            "('DRAFT','EXTRACTION_PENDING','UNDER_REVIEW','APPROVED',"
            "'ACTIVE','SUPERSEDED','WITHDRAWN','EXPIRED','REJECTED')",
            name="ck_policy_obligations_approval_state_valid",
        ),
        CheckConstraint(
            "effective_date IS NULL OR expiry_date IS NULL OR expiry_date >= effective_date",
            name="ck_policy_obligations_expiry_after_effective",
        ),
        CheckConstraint(
            "length(trim(obligation_id)) > 0",
            name="ck_policy_obligations_obligation_id_not_blank",
        ),
        CheckConstraint(
            "version > 0",
            name="ck_policy_obligations_version_positive",
        ),
        Index("ix_policy_obligations_organisation_id", "organisation_id"),
        Index("ix_policy_obligations_obligation_id", "obligation_id"),
        Index("ix_policy_obligations_source_clause_id", "source_clause_id"),
        Index("ix_policy_obligations_source_document_id", "source_document_id"),
        Index("ix_policy_obligations_approval_state", "approval_state"),
        Index("ix_policy_obligations_org_state", "organisation_id", "approval_state"),
        Index("ix_policy_obligations_category", "obligation_category"),
        Index("ix_policy_obligations_material_category", "material_category_id"),
        Index("ix_policy_obligations_industrial_activity", "industrial_activity_id"),
        Index("ix_policy_obligations_jurisdiction", "geographic_jurisdiction_id"),
        Index("ix_policy_obligations_supersedes", "supersedes_obligation_id"),
        Index("ix_policy_obligations_effective_date", "effective_date"),
        Index("ix_policy_obligations_expiry_date", "expiry_date"),
        Index(
            "uq_policy_obligations_obligation_id_org",
            "obligation_id",
            "organisation_id",
            unique=True,
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    obligation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    obligation_category: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    source_clause_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_clauses.id", ondelete="SET NULL"),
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
    source_authority_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("regulatory_authorities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    responsible_entity_type_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("regulatory_entity_types.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    applicable_organisation_type: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    applicable_facility_type: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    industrial_activity_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_activities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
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
    required_evidence_type_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    supersedes_obligation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_obligations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    severity_classification: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'MEDIUM'"), index=True
    )
    verification_state: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )
    approval_state: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'DRAFT'"), index=True
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    source_clause: Mapped[PolicyClause | None] = relationship()
    source_document: Mapped[PolicyDocument | None] = relationship()
    source_document_version: Mapped[PolicyDocumentVersion | None] = relationship()
    source_authority: Mapped[RegulatoryAuthority | None] = relationship()
    responsible_entity_type: Mapped[RegulatoryEntityType | None] = relationship()
    industrial_activity: Mapped[IndustrialActivity | None] = relationship()
    material_category: Mapped[MaterialCategory | None] = relationship()
    geographic_jurisdiction: Mapped[Jurisdiction | None] = relationship()
    versions: Mapped[list[PolicyObligationVersion]] = relationship(
        back_populates="obligation", cascade="all, delete-orphan"
    )
    reviews: Mapped[list[PolicyObligationReview]] = relationship(
        back_populates="obligation", cascade="all, delete-orphan"
    )
    supersedes: Mapped[PolicyObligation | None] = relationship(
        remote_side="PolicyObligation.id", foreign_keys=[supersedes_obligation_id]
    )
    applicability_rules: Mapped[list[ApplicabilityRule]] = relationship(
        back_populates="obligation", cascade="all, delete-orphan"
    )

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    @property
    def is_active(self) -> bool:
        return self.approval_state == "ACTIVE"

    @property
    def is_approved(self) -> bool:
        return self.approval_state in ("APPROVED", "ACTIVE")

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyObligation {self.obligation_id} state={self.approval_state}>"
