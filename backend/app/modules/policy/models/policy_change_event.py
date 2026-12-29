"""Policy change event model.

Records a detected regulatory change (new document, amendment, supersession,
repeal, changed clause/threshold/effective date/exemption/reference). Links
to affected obligations, rules, profiles, organisations, facilities and
materials. AI-generated suggestions require human review.

Original documents and previous versions are preserved; nothing is
overwritten. A detected amendment does not automatically declare an
organisation non-compliant.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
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
    from app.modules.policy.models.policy_document import PolicyDocument
    from app.modules.policy.models.policy_document_version import (
        PolicyDocumentVersion,
    )


class PolicyChangeEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A detected regulatory change event."""

    __tablename__ = "policy_change_events"
    __table_args__ = (
        CheckConstraint(
            "change_type IN "
            "('new_document','amendment','supersession','repeal',"
            "'changed_clause','changed_threshold','changed_effective_date',"
            "'changed_exemption','changed_reference')",
            name="ck_policy_change_events_change_type_valid",
        ),
        CheckConstraint(
            "impact_classification IN "
            "('CONFIRMED_IMPACT','POTENTIAL_IMPACT','REQUIRES_REVIEW',"
            "'NO_IDENTIFIED_IMPACT')",
            name="ck_policy_change_events_impact_classification_valid",
        ),
        CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_change_events_review_status_valid",
        ),
        Index("ix_policy_change_events_organisation_id", "organisation_id"),
        Index("ix_policy_change_events_change_type", "change_type"),
        Index("ix_policy_change_events_impact_classification", "impact_classification"),
        Index("ix_policy_change_events_review_status", "review_status"),
        Index("ix_policy_change_events_created_at", "created_at"),
        Index("ix_policy_change_events_source_document", "source_document_id"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    change_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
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
    previous_document_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_document_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    affected_obligation_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    affected_rule_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    affected_profile_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    affected_organisation_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    affected_facility_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    affected_material_ids: Mapped[list[UUID]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    impact_classification: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'REQUIRES_REVIEW'")
    )
    reassessment_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    reassessment_scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewer_decision: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_suggested: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    # Relationships
    organisation: Mapped[Organisation | None] = relationship()
    source_document: Mapped[PolicyDocument | None] = relationship(
        foreign_keys=[source_document_id]
    )
    source_document_version: Mapped[PolicyDocumentVersion | None] = relationship(
        foreign_keys=[source_document_version_id]
    )
    previous_document_version: Mapped[PolicyDocumentVersion | None] = relationship(
        foreign_keys=[previous_document_version_id]
    )
    reviewer: Mapped[User | None] = relationship()

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyChangeEvent {self.change_type} impact={self.impact_classification}>"
