from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, Text, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.material_alias import MaterialAlias
    from app.models.material_profile import MaterialProfile
    from app.models.material_property_observation import MaterialPropertyObservation


class MaterialConcept(Base, UUIDPrimaryKeyMixin):
    """A canonical material concept in the material ontology.

    Columns align with the material ontology schema created by migration
    ``0005_material_ontology``.
    """

    __tablename__ = "material_concepts"

    canonical_code: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    preferred_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    family_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )
    material_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    resource_classification: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    physical_form: Mapped[str | None] = mapped_column(String(100), nullable=True)
    canonical_unit_category: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    ontology_version: Mapped[str] = mapped_column(String(64), nullable=False)
    lifecycle_status: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default=text("'ACTIVE'")
    )
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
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
    profiles: Mapped[list[MaterialProfile]] = relationship(
        back_populates="material_concept",
    )
    observations: Mapped[list[MaterialPropertyObservation]] = relationship(
        back_populates="material_concept",
    )
    aliases: Mapped[list[MaterialAlias]] = relationship(
        back_populates="material_concept",
        cascade="all, delete-orphan",
    )
