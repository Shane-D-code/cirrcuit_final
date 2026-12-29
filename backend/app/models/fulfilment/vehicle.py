"""Phase 6: Vehicle information and capacity (Module A, Module C).

Vehicles belong to a transporter and carry capacity (tonnes / cubic metres).
Each load references a vehicle, so dispatch weight can be validated against
vehicle capacity.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.fulfilment.enums import VehicleStatus, VehicleType

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.models.fulfilment.load import Load
    from app.models.fulfilment.transporter import Transporter


class Vehicle(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A vehicle operated by a transporter, with declared capacity."""

    __tablename__ = "vehicles"
    __table_args__ = (
        CheckConstraint(
            "capacity_weight_tonnes >= 0",
            name="ck_vehicles_capacity_weight_non_negative",
        ),
        CheckConstraint(
            "capacity_volume_cubic_meters >= 0",
            name="ck_vehicles_capacity_volume_non_negative",
        ),
        Index("ix_vehicles_transporter_id", "transporter_id"),
        Index("ix_vehicles_vehicle_identifier", "vehicle_identifier", unique=True),
    )

    transporter_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transporters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Owning organisation (denormalised for tenant row-level security).",
    )
    vehicle_identifier: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    vehicle_type: Mapped[str] = mapped_column(
        Enum(
            VehicleType,
            name="vehicle_type",
            native_enum=True,
            values_callable=lambda enum_class: [m.value for m in enum_class],
        ),
        nullable=False,
    )
    capacity_weight_tonnes: Mapped[float] = mapped_column(
        nullable=False,
        server_default=text("0"),
        default=0.0,
    )
    capacity_volume_cubic_meters: Mapped[float] = mapped_column(
        nullable=False,
        server_default=text("0"),
        default=0.0,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'ACTIVE'::varchar"),
        default="ACTIVE",
    )
    driver_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    driver_licence: Mapped[str | None] = mapped_column(String(100), nullable=True)

    transporter: Mapped[Transporter] = relationship(back_populates="vehicles")
    loads: Mapped[list[Load]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )

    @property
    def status_enum(self) -> VehicleStatus:
        return VehicleStatus(self.status)

    @property
    def vehicle_type_enum(self) -> VehicleType:
        return VehicleType(self.vehicle_type)

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<Vehicle {self.vehicle_identifier} type={self.vehicle_type} status={self.status}>"


__all__ = ["Vehicle"]
