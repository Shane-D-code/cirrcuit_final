from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.material_property_observation import MaterialPropertyObservation


class MeasurementCondition(Base, TimestampMixin):
    """Measurement conditions for a material property observation.

    Captures the environmental and experimental conditions under which
    a property measurement was taken, such as temperature, pressure,
    moisture basis, sample preparation, and test method.

    Each observation may have zero or one measurement condition record.
    Missing conditions are represented by NULL values; conditions are
    never inferred or assumed.
    """

    __tablename__ = "measurement_conditions"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    material_property_observation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey(
            "material_property_observations.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    temperature_celsius: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    pressure_pa: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    moisture_basis: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    dry_wet_basis: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )
    sample_preparation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    particle_size_fraction: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    test_method: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    testing_standard: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    instrument_or_laboratory: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    measurement_duration_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    environmental_conditions: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Reference to the parent observation
    observation: Mapped[MaterialPropertyObservation] = relationship(
        foreign_keys=[material_property_observation_id],
    )
