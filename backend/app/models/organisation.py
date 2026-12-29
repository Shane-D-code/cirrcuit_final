from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.membership import OrganisationMembership
    from app.models.user import User


class Organisation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "organisations"
    __table_args__ = (
        CheckConstraint("length(trim(name)) > 0", name="name_not_blank"),
        CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'",
            name="slug_format",
        ),
        CheckConstraint(
            "verification_status IN ('DRAFT','SUBMITTED','UNDER_REVIEW','VERIFIED','REJECTED','SUSPENDED')",
            name="ck_organisations_verification_status",
        ),
    )

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    industry_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true(),
    )

    # --- Module B: Business types ---
    # Organisations may have multiple business capabilities. Stored as a
    # validated text array; values are drawn from the business_type domain
    # (WASTE_GENERATOR, BUYER, RECYCLER, TRANSPORTER). Platform operator
    # privileges are managed separately through membership roles.
    business_types: Mapped[list[str] | None] = mapped_column(
        ARRAY(String(50)),
        nullable=True,
        comment="Business capabilities of the organisation (e.g. WASTE_GENERATOR, BUYER).",
    )

    # --- Module D: Organisation verification ---
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    registration_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    organisation_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    registered_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'DRAFT'::varchar"),
        default="DRAFT",
        index=True,
    )
    verification_documents: Mapped[list[dict] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Verification documents submitted by the organisation.",
    )
    submitted_by_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewer_user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_history: Mapped[list[dict] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Append-only history of verification state changes.",
    )

    users: Mapped[list[User]] = relationship(
        back_populates="organisation",
        foreign_keys="[User.organisation_id]",
    )
    memberships: Mapped[list[OrganisationMembership]] = relationship(
        back_populates="organisation", cascade="all, delete-orphan"
    )

    @property
    def is_verified(self) -> bool:
        return self.verification_status == "VERIFIED"

    @property
    def can_access_exchange(self) -> bool:
        """Unverified organisations cannot access restricted Exchange capabilities."""
        return self.is_active and self.verification_status == "VERIFIED"


__all__ = ["Organisation"]
