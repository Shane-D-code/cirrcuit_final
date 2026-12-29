"""Required evidence type reference model.

Types of evidence that a policy obligation may require.  NULL organisation_id
marks a global reference.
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
    from app.models.organisation import Organisation


class RequiredEvidenceType(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A type of evidence required to satisfy a regulatory obligation."""

    __tablename__ = "required_evidence_types"
    __table_args__ = (
        CheckConstraint(
            "length(trim(code)) > 0", name="ck_required_evidence_types_code_not_blank"
        ),
        Index("ix_required_evidence_types_code", "code"),
        Index("ix_required_evidence_types_org", "organisation_id"),
        Index(
            "ix_required_evidence_types_code_org",
            "code",
            "organisation_id",
            unique=True,
        ),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    validity_period_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    acceptable_sources: Mapped[list[str] | None] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=text("true"))

    organisation: Mapped[Organisation | None] = relationship()

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RequiredEvidenceType {self.code}: {self.name}>"
