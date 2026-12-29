"""Applicability condition model.

An individual condition within an applicability rule. Conditions are grouped
(condition_group) so that explicit logical operators can be expressed: AND
within a group, OR across groups (the rule's rule_logic). Each condition has
a type, operator, value, negation flag and required flag. Missing required
inputs yield an INDETERMINATE result.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.policy.models.applicability_rule import ApplicabilityRule


class ApplicabilityCondition(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single condition within an applicability rule."""

    __tablename__ = "applicability_conditions"
    __table_args__ = (
        CheckConstraint(
            "condition_type IN "
            "('organisation_type','organisation_verification',"
            "'facility_type','facility_location','industrial_activity',"
            "'material_category','intended_application','quantity_threshold',"
            "'regulatory_jurisdiction','permit_status','effective_date',"
            "'exemption')",
            name="ck_applicability_conditions_condition_type_valid",
        ),
        CheckConstraint(
            "operator IN "
            "('equals','not_equals','in','not_in','greater_than',"
            "'greater_than_or_equal','less_than','less_than_or_equal',"
            "'contains','not_contains','is_null','is_not_null')",
            name="ck_applicability_conditions_operator_valid",
        ),
        CheckConstraint(
            "group_logic IN ('AND','OR')",
            name="ck_applicability_conditions_group_logic_valid",
        ),
        CheckConstraint(
            "condition_group > 0",
            name="ck_applicability_conditions_group_positive",
        ),
        Index("ix_applicability_conditions_rule_id", "rule_id"),
        Index("ix_applicability_conditions_rule_group", "rule_id", "condition_group"),
        Index("ix_applicability_conditions_condition_type", "condition_type"),
    )

    rule_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("applicability_rules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    condition_group: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    group_logic: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'AND'")
    )
    condition_type: Mapped[str] = mapped_column(String(64), nullable=False)
    operator: Mapped[str] = mapped_column(String(32), nullable=False)
    value: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    negation: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )

    rule: Mapped[ApplicabilityRule] = relationship(back_populates="conditions")

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ApplicabilityCondition {self.condition_type} {self.operator} group={self.condition_group}>"
