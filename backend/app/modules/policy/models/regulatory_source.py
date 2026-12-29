"""Regulatory source model.

An official source website / document repository for a regulatory authority.
Sources are scoped to their authority (tenancy inherited through the
authority's ``organisation_id``).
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
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.policy.regulatory_authority import RegulatoryAuthority


class RegulatorySource(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """An official source website or document repository."""

    __tablename__ = "regulatory_sources"
    __table_args__ = (
        CheckConstraint(
            "length(trim(url)) > 0", name="ck_regulatory_sources_url_not_blank"
        ),
        Index("ix_regulatory_sources_authority_id", "authority_id"),
        Index("ix_regulatory_sources_name", "name"),
    )

    authority_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("regulatory_authorities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    access_terms: Mapped[str | None] = mapped_column(Text, nullable=True)
    rate_limit_guidance: Mapped[str | None] = mapped_column(Text, nullable=True)
    reliability_score: Mapped[float | None] = mapped_column(nullable=True)
    last_monitored_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    authority: Mapped[RegulatoryAuthority] = relationship(back_populates="sources")

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RegulatorySource {self.name} ({self.url})>"
