"""Applicability rule model.

A versioned, deterministic rule that decides whether an obligation applies to
a particular organisation, facility, material or industrial activity. Rules
are evaluated by the applicability engine (app/modules/policy/applicability_engine/),
never by an LLM. Rule versions are immutable snapshots.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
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
    from app.modules.policy.models.applicability_condition import ApplicabilityCondition
    from app.modules.policy.models.applicability_rule_review import (
        ApplicabilityRuleReview,
    )
    from app.modules.policy.models.applicability_rule_version import (
        ApplicabilityRuleVersion,
    )
    from app.modules.policy.models.policy_obligation import PolicyObligation


class ApplicabilityRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A deterministic rule governing whether an obligation applies."""

    __tablename__ = "applicability_rules"
    __table_args__ = (
        CheckConstraint(
            "rule_logic IN ('AND','OR')",
            name="ck_applicability_rules_rule_logic_valid",
        ),
        CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_applicability_rules_review_status_valid",
        ),
        CheckConstraint(
            "approval_state IN "
            "('DRAFT','EXTRACTION_PENDING','UNDER_REVIEW','APPROVED',"
            "'ACTIVE','SUPERSEDED','WITHDRAWN','EXPIRED','REJECTED')",
            name="ck_applicability_rules_approval_state_valid",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_from IS NULL OR effective_to >= effective_from",
            name="ck_applicability_rules_effective_to_after_from",
        ),
        CheckConstraint(
            "version > 0",
            name="ck_applicability_rules_version_positive",
        ),
        CheckConstraint(
            "length(trim(rule_id)) > 0",
            name="ck_applicability_rules_rule_id_not_blank",
        ),
        Index("ix_applicability_rules_organisation_id", "organisation_id"),
        Index("ix_applicability_rules_rule_id", "rule_id"),
        Index("ix_applicability_rules_obligation_id", "obligation_id"),
        Index("ix_applicability_rules_is_active", "is_active"),
        Index("ix_applicability_rules_review_status", "review_status"),
        Index("ix_applicability_rules_org_state", "organisation_id", "approval_state"),
        Index("ix_applicability_rules_effective_from", "effective_from"),
        Index("ix_applicability_rules_effective_to", "effective_to"),
        Index(
            "uq_applicability_rules_rule_id_org",
            "rule_id",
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
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    obligation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_obligations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_clause_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    rule_logic: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'AND'")
    )
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"), index=True
    )
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    approval_state: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'DRAFT'"), index=True
    )
    test_cases: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    obligation: Mapped[PolicyObligation | None] = relationship(
        back_populates="applicability_rules"
    )
    conditions: Mapped[list[ApplicabilityCondition]] = relationship(
        back_populates="rule",
        cascade="all, delete-orphan",
        order_by="ApplicabilityCondition.sort_order",
    )
    versions: Mapped[list[ApplicabilityRuleVersion]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )
    reviews: Mapped[list[ApplicabilityRuleReview]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ApplicabilityRule {self.rule_id} active={self.is_active}>"
