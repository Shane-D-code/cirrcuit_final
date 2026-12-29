"""Policy clause model.

An extracted clause / section candidate from a policy document, with page
anchors, clause type and provenance.  AI-extracted clauses are candidates
only; only an approved extraction can be treated as a verified policy clause.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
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
    from app.models.policy.policy_clause_version import (
        PolicyClauseVersion,
    )
    from app.models.policy.policy_document import PolicyDocument
    from app.models.policy.policy_document_version import (
        PolicyDocumentVersion,
    )


class PolicyClause(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A single clause / section within a policy document."""

    __tablename__ = "policy_clauses"
    __table_args__ = (
        CheckConstraint(
            "clause_type IN "
            "('OBLIGATION','PROHIBITION','PERMISSION','EXCEPTION',"
            "'EXEMPTION','DEFINITION','CONDITION')",
            name="ck_policy_clauses_clause_type_valid",
        ),
        CheckConstraint(
            "verification_status IN ('unverified','verified')",
            name="ck_policy_clauses_verification_status",
        ),
        CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_clauses_review_status",
        ),
        Index("ix_policy_clauses_document_id", "document_id"),
        Index("ix_policy_clauses_document_version_id", "document_version_id"),
        Index("ix_policy_clauses_clause_reference", "clause_reference"),
        Index("ix_policy_clauses_clause_type", "clause_type"),
        Index("ix_policy_clauses_organisation_id", "organisation_id"),
        Index("ix_policy_clauses_org_type", "organisation_id", "clause_type"),
        Index("ix_policy_clauses_org_review", "organisation_id", "review_status"),
        Index(
            "ix_policy_clauses_doc_clause",
            "document_id",
            "clause_reference",
            unique=True,
        ),
        Index("ix_policy_clauses_supersedes_clause_id", "supersedes_clause_id"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_document_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    clause_reference: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True
    )
    clause_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    clause_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    clause_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_heading: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bounding_box: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    extraction_confidence: Mapped[float | None] = mapped_column(nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    supersedes_clause_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_clauses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    document: Mapped[PolicyDocument] = relationship(back_populates="clauses")
    document_version: Mapped[PolicyDocumentVersion | None] = relationship()
    versions: Mapped[list[PolicyClauseVersion]] = relationship(
        back_populates="clause", cascade="all, delete-orphan"
    )
    supersedes: Mapped[PolicyClause | None] = relationship(
        remote_side="PolicyClause.id", foreign_keys=[supersedes_clause_id]
    )

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyClause {self.clause_reference} ({self.clause_type})>"
