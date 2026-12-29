"""Regulatory authority model.

An issuing authority (MoEFCC, CPCB, SPCB, e-Gazette, BIS, ...).  NULL
``organisation_id`` marks a global reference authority visible to every
organisation, mirroring ``Standard.is_global_reference``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation


class RegulatoryAuthority(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An issuing regulatory authority."""

    __tablename__ = "regulatory_authorities"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('unverified','verified')",
            name="ck_regulatory_authorities_verification_status",
        ),
        Index("ix_regulatory_authorities_name", "name"),
        Index("ix_regulatory_authorities_jurisdiction", "jurisdiction"),
        Index(
            "ix_regulatory_authorities_org_status",
            "organisation_id",
            "verification_status",
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    jurisdiction: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    authority_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_tier: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'unverified'")
    )
    contact_metadata: Mapped[dict | None] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    organisation: Mapped[Organisation | None] = relationship()
    sources: Mapped[list[RegulatorySource]] = relationship(
        back_populates="authority", cascade="all, delete-orphan"
    )

    if TYPE_CHECKING:
        from app.models.policy.regulatory_source import RegulatorySource

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RegulatoryAuthority {self.name} ({self.jurisdiction})>"
