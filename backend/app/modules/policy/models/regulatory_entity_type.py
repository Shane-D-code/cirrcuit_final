"""Regulatory entity type reference model.

Types of regulated entities (e.g. thermal power plant, cement manufacturer,
waste processor, transporter).  NULL organisation_id marks a global reference.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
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


class RegulatoryEntityType(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A type of regulatory entity referenced by obligations."""

    __tablename__ = "regulatory_entity_types"
    __table_args__ = (
        CheckConstraint(
            "length(trim(code)) > 0", name="ck_regulatory_entity_types_code_not_blank"
        ),
        Index("ix_regulatory_entity_types_code", "code"),
        Index("ix_regulatory_entity_types_org", "organisation_id"),
        Index(
            "ix_regulatory_entity_types_code_org",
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
    is_active: Mapped[bool] = mapped_column(nullable=False, server_default=text("true"))

    organisation: Mapped[Organisation | None] = relationship()

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<RegulatoryEntityType {self.code}: {self.name}>"
