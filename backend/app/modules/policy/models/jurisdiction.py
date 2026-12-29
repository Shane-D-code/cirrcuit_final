"""Jurisdiction reference model.

A legal jurisdiction (e.g. India, a specific Indian state).  NULL
organisation_id marks a global reference.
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
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation


class Jurisdiction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A legal jurisdiction referenced by policy documents and obligations."""

    __tablename__ = "jurisdictions"
    __table_args__ = (
        CheckConstraint(
            "length(trim(code)) > 0", name="ck_jurisdictions_code_not_blank"
        ),
        Index("ix_jurisdictions_code", "code"),
        Index("ix_jurisdictions_org", "organisation_id"),
        Index("ix_jurisdictions_code_org", "code", "organisation_id", unique=True),
    )

    organisation_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'India'")
    )
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=text("true"))

    organisation: Mapped[Organisation | None] = relationship()

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Jurisdiction {self.code}: {self.name}>"
