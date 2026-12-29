from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, String, Text, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.material_property_observation import MaterialPropertyObservation


class PropertyDefinition(Base, UUIDPrimaryKeyMixin):
    """A definition of a measurable material property.

    Columns align with the material ontology schema created by migration
    ``0005_material_ontology``.
    """

    __tablename__ = "material_property_definitions"

    property_code: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    preferred_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    property_category: Mapped[str] = mapped_column(String(100), nullable=False)
    data_type: Mapped[str] = mapped_column(String(50), nullable=False)
    canonical_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    measurement_dimension: Mapped[str] = mapped_column(String(64), nullable=False)
    measurement_method: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_quantitative: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    is_condition_dependent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    is_identity_defining: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    applicable_material_types: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        default=list,
        server_default=text("'{}'"),
    )
    valid_measurement_units: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )
    min_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    ontology_version: Mapped[str] = mapped_column(String(64), nullable=False)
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
    observations: Mapped[list[MaterialPropertyObservation]] = relationship(
        back_populates="property_definition",
    )
