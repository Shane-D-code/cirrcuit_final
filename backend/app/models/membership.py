"""Phase 2: Organisation membership model.

A user may belong to multiple organisations through OrganisationMembership
records. The user's active tenant context (used for request scoping) is
derived from the membership they have switched to, not from the legacy
users.organisation_id column alone.

Membership lifecycle:
  PENDING -> ACTIVE -> SUSPENDED / REVOKED / EXPIRED
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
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


class MembershipStatus(StrEnum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class OrganisationMembership(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Links a user to an organisation with a status and role.

    The legacy users.organisation_id remains as the user's *primary*
    organisation (set at registration). OrganisationMembership is the
    authoritative source for multi-organisation access: a user can switch
    their active tenant context to any organisation where they hold an
    ACTIVE membership.
    """

    __tablename__ = "organisation_memberships"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING','ACTIVE','SUSPENDED','REVOKED','EXPIRED')",
            name="ck_organisation_memberships_status",
        ),
        Index("ix_organisation_memberships_user_id", "user_id"),
        Index("ix_organisation_memberships_org_status", "organisation_id", "status"),
        Index("ix_organisation_memberships_user_status", "user_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[MembershipStatus] = mapped_column(
        Enum(
            MembershipStatus,
            name="membership_status",
            native_enum=True,
            values_callable=lambda enum_class: [member.value for member in enum_class],
        ),
        nullable=False,
        default=MembershipStatus.PENDING,
        server_default=text("'PENDING'::membership_status"),
    )
    role: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'VIEWER'::user_role"),
    )
    invited_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    invited_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped[User] = relationship(
        foreign_keys=[user_id], back_populates="memberships"
    )
    organisation: Mapped[Organisation] = relationship(back_populates="memberships")
    inviter: Mapped[User | None] = relationship(foreign_keys=[invited_by_user_id])

    @property
    def is_active(self) -> bool:
        return self.status == MembershipStatus.ACTIVE

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return (
            f"<OrganisationMembership user={self.user_id} "
            f"org={self.organisation_id} status={self.status}>"
        )


__all__ = ["MembershipStatus", "OrganisationMembership"]
