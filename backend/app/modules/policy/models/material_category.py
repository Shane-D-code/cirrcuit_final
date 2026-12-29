"""Material category reference model.

Reference categories for materials handled under regulatory obligations.
First implementation focuses on fly ash; the table is extensible to other
waste categories.  NULL organisation_id marks a global reference.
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


class MaterialCategory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A material category referenced by regulatory obligations."""

    __tablename__ = "material_categories"
    __table_args__ = (
        CheckConstraint(
            "length(trim(code)) > 0", name="ck_material_categories_code_not_blank"
        ),
        Index("ix_material_categories_code", "code"),
        Index("ix_material_categories_org", "organisation_id"),
        Index(
            "ix_material_categories_code_org", "code", "organisation_id", unique=True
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
        return f"<MaterialCategory {self.code}: {self.name}>"
