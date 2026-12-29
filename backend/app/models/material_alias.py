"""Material alias model.

Material aliases provide alternative names or identifiers for a canonical
MaterialConcept, supporting search and discovery across different naming
conventions used by different organisations, standards, or data sources.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.material_concept import MaterialConcept


class MaterialAlias(Base, UUIDPrimaryKeyMixin):
    """An alternative name or identifier for a canonical material concept.

    Aliases allow a material concept to be referenced by multiple names
    (e.g. trade names, legacy identifiers, regional names) while maintaining
    a single canonical identity. Each alias is scoped to an organisation
    or is global (organisation_id is NULL).
    """

    __tablename__ = "material_aliases"

    __table_args__ = (
        CheckConstraint(
            "length(trim(alias_name)) > 0",
            name="ck_material_aliases_alias_name_not_blank",
        ),
        UniqueConstraint(
            "material_concept_id",
            "alias_name",
            "organisation_id",
            name="uq_material_aliases_concept_alias_org",
        ),
    )

    material_concept_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_concepts.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )
    alias_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    alias_type: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'SYNONYM'")
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    is_verified: Mapped[bool] = mapped_column(
        nullable=False, server_default=text("false")
    )
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    # Relationships
    material_concept: Mapped[MaterialConcept] = relationship(
        back_populates="aliases",
    )

    @property
    def is_global_reference(self) -> bool:
        return self.organisation_id is None
