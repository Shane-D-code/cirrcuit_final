"""Phase 2: Evidence access grant model.

Evidence access grants allow an organisation to grant access to specific
documents to defined parties for a specific transaction, with expiration
and revocation, plus an access history audit trail.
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
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.organisation import Organisation
    from app.models.user import User
    from app.modules.ingestion.models import IndustrialDocument


class EvidenceAccessGrant(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A time-bound grant of access to a specific document for a party.

    The grant is scoped to a document, a receiving organisation (and/or a
    specific user), and an optional transaction reference. Access history
    is recorded through audit events rather than a mutable access_log
    column, keeping the append-only audit principle.
    """

    __tablename__ = "evidence_access_grants"
    __table_args__ = (
        CheckConstraint(
            "expires_at > created_at",
            name="ck_evidence_access_grants_expires_after_created",
        ),
        Index("ix_evidence_access_grants_document_id", "document_id"),
        Index(
            "ix_evidence_access_grants_grantee_org",
            "grantee_organisation_id",
        ),
        Index("ix_evidence_access_grants_expires_at", "expires_at"),
    )

    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    grantee_organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    grantee_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    transaction_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
    )
    granted_by_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    document: Mapped[IndustrialDocument] = relationship()
    grantee_organisation: Mapped[Organisation] = relationship(
        foreign_keys=[grantee_organisation_id]
    )
    grantee_user: Mapped[User | None] = relationship(foreign_keys=[grantee_user_id])
    grantor: Mapped[User] = relationship(foreign_keys=[granted_by_user_id])

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None

    @property
    def is_expired(self) -> bool:
        from datetime import UTC

        return self.expires_at < datetime.now(UTC)

    @property
    def is_active(self) -> bool:
        return not self.is_revoked and not self.is_expired

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<EvidenceAccessGrant doc={self.document_id} "
            f"grantee_org={self.grantee_organisation_id}>"
        )


__all__ = ["EvidenceAccessGrant"]
