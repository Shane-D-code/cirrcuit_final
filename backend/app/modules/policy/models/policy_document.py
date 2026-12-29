"""Policy document model.

A registered regulatory document (Act, Rule, Gazette notification, amendment,
order, circular, guideline, standard, draft notification, consent/permit
requirement, official administrative publication).  Publication date and
effective date are tracked separately; a later document does not automatically
repeal an earlier one, and legal effect is not inferred from titles.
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
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation
    from app.models.policy.regulatory_authority import RegulatoryAuthority


class PolicyDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A registered regulatory document."""

    __tablename__ = "policy_documents"
    __table_args__ = (
        CheckConstraint(
            "length(trim(document_id)) > 0",
            name="ck_policy_documents_document_id_not_blank",
        ),
        CheckConstraint(
            "length(trim(title)) > 0", name="ck_policy_documents_title_not_blank"
        ),
        CheckConstraint(
            "document_type IN "
            "('ACT','RULE','GAZETTE_NOTIFICATION','AMENDMENT',"
            "'GOVERNMENT_ORDER','DIRECTION','CIRCULAR',"
            "'REGULATORY_GUIDELINE','TECHNICAL_STANDARD',"
            "'DRAFT_NOTIFICATION','CONSENT_PERMIT_REQUIREMENT',"
            "'OFFICIAL_ADMINISTRATIVE_PUBLICATION')",
            name="ck_policy_documents_document_type_valid",
        ),
        CheckConstraint(
            "verification_status IN ('unverified','verified')",
            name="ck_policy_documents_verification_status",
        ),
        CheckConstraint(
            "review_status IN "
            "('pending','completed','review_required','approved',"
            "'rejected','superseded','withdrawn')",
            name="ck_policy_documents_review_status",
        ),
        CheckConstraint(
            "(effective_date IS NULL) OR (publication_date IS NULL) "
            "OR (effective_date >= publication_date)",
            name="ck_policy_documents_effective_after_publication",
        ),
        Index("ix_policy_documents_document_id", "document_id"),
        Index("ix_policy_documents_issuing_authority_id", "issuing_authority_id"),
        Index("ix_policy_documents_document_type", "document_type"),
        Index("ix_policy_documents_jurisdiction", "jurisdiction"),
        Index("ix_policy_documents_org_status", "organisation_id", "review_status"),
        Index("ix_policy_documents_org_type", "organisation_id", "document_type"),
        Index("ix_policy_documents_org_effective", "organisation_id", "effective_date"),
        Index(
            "ix_policy_documents_org_sha_active",
            "organisation_id",
            "sha256_checksum",
            postgresql_where=text("sha256_checksum IS NOT NULL"),
        ),
        Index("ix_policy_documents_supersedes_document_id", "supersedes_document_id"),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    document_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    issuing_authority_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("regulatory_authorities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    jurisdiction: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    storage_key: Mapped[str | None] = mapped_column(String(512), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'pending'")
    )
    supersedes_document_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("policy_documents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    organisation: Mapped[Organisation | None] = relationship()
    issuing_authority: Mapped[RegulatoryAuthority | None] = relationship()
    versions: Mapped[list[PolicyDocumentVersion]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    amendments_made: Mapped[list[PolicyAmendment]] = relationship(
        back_populates="amends_document",
        foreign_keys="PolicyAmendment.amends_document_id",
        cascade="all, delete-orphan",
    )
    amendments_received: Mapped[list[PolicyAmendment]] = relationship(
        back_populates="amended_document",
        foreign_keys="PolicyAmendment.amended_document_id",
        cascade="all, delete-orphan",
    )
    supersedes: Mapped[PolicyDocument | None] = relationship(
        remote_side="PolicyDocument.id", foreign_keys=[supersedes_document_id]
    )

    if TYPE_CHECKING:
        from app.models.policy.policy_amendment import PolicyAmendment
        from app.models.policy.policy_clause import PolicyClause
        from app.models.policy.policy_document_version import (
            PolicyDocumentVersion,
        )
        from app.models.policy.policy_extraction import PolicyExtraction

    clauses: Mapped[list[PolicyClause]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    extractions: Mapped[list[PolicyExtraction]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<PolicyDocument {self.document_id} ({self.document_type})>"
