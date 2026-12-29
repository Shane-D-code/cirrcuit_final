"""Phase 2: Organisation invitation model.

Invitations allow an organisation administrator to invite a user to join
an organisation. Invitations have an expiry and can be accepted (creating
an OrganisationMembership) or revoked.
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
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.organisation import Organisation
    from app.models.user import User


class OrganisationInvitation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An invitation for a user to join an organisation.

    The `token` is an unguessable value delivered out-of-band (email).
    Acceptance creates an OrganisationMembership (PENDING -> ACTIVE once
    accepted) and marks the invitation as accepted.
    """

    __tablename__ = "organisation_invitations"
    __table_args__ = (
        CheckConstraint(
            "expires_at > created_at",
            name="ck_organisation_invitations_expires_after_created",
        ),
        Index("ix_organisation_invitations_org_email", "organisation_id", "email"),
        Index("ix_organisation_invitations_token", "token", unique=True),
        Index("ix_organisation_invitations_expires_at", "expires_at"),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    role: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'VIEWER'::user_role"),
    )
    invited_by_user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )
    token: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    accepted_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    organisation: Mapped[Organisation] = relationship()
    inviter: Mapped[User] = relationship(foreign_keys=[invited_by_user_id])
    acceptor: Mapped[User | None] = relationship(foreign_keys=[accepted_by_user_id])

    @property
    def is_expired(self) -> bool:
        from datetime import UTC

        return self.expires_at < datetime.now(UTC)

    @property
    def is_accepted(self) -> bool:
        return self.accepted_at is not None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<OrganisationInvitation org={self.organisation_id} email={self.email}>"


__all__ = ["OrganisationInvitation"]
