"""Batch 04: ResourceFlow model.

A resource flow describes material moving between a source process and a
destination process (or application).  The flow_type distinguishes a possible
reuse opportunity (POTENTIAL_RESOURCE_FLOW) from a transfer that actually
occurred (ACTUAL_RESOURCE_TRANSFER); the two are never conflated.

Quantities are only stored when the source provides them and are never
invented or aggregated across incompatible units or periods.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

from app.models.industrial_application import IndustrialApplication
from app.models.material_profile import MaterialProfile
from app.models.organisation import Organisation
from app.modules.knowledge_graph.models.facility import Facility
from app.modules.knowledge_graph.models.industrial_process import IndustrialProcess


class ResourceFlow(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A material flow between source and destination industrial entities."""

    __tablename__ = "resource_flows"
    __table_args__ = (
        CheckConstraint(
            "flow_type IN ('MATERIAL_INPUT','PRODUCT_OUTPUT','WASTE_OUTPUT',"
            "'BYPRODUCT_OUTPUT','RECOVERED_RESOURCE','POTENTIAL_RESOURCE_FLOW',"
            "'ACTUAL_RESOURCE_TRANSFER')",
            name="ck_resource_flows_flow_type",
        ),
        CheckConstraint(
            "flow_status IN ('PROPOSED','UNDER_REVIEW','VERIFIED','REJECTED',"
            "'EXPIRED','RETIRED')",
            name="ck_resource_flows_flow_status",
        ),
        CheckConstraint(
            "(quantity IS NULL) OR (quantity_unit IS NOT NULL)",
            name="ck_resource_flows_quantity_requires_unit",
        ),
        Index("ix_resource_flows_source_facility", "source_facility_id"),
        Index("ix_resource_flows_source_process", "source_process_id"),
        Index("ix_resource_flows_destination_facility", "destination_facility_id"),
        Index("ix_resource_flows_destination_process", "destination_process_id"),
        Index(
            "ix_resource_flows_destination_application", "destination_application_id"
        ),
        Index("ix_resource_flows_material_profile", "material_profile_id"),
        Index("ix_resource_flows_flow_type", "flow_type"),
        Index("ix_resource_flows_flow_status", "flow_status"),
        Index("ix_resource_flows_reporting_period", "reporting_period"),
        Index("ix_resource_flows_organisation", "organisation_id"),
    )

    source_facility_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_process_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_processes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_material_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True, index=True
    )
    destination_facility_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("facilities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    destination_process_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_processes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    destination_application_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("industrial_applications.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    material_profile_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("material_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    batch_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    flow_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    quantity: Mapped[float | None] = mapped_column(nullable=True)
    quantity_unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reporting_period: Mapped[str | None] = mapped_column(String(64), nullable=True)
    flow_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'PROPOSED'")
    )
    evidence_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'UNVERIFIED'")
    )
    organisation_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("organisations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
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

    source_facility: Mapped[Facility | None] = relationship(
        foreign_keys=[source_facility_id],
    )
    destination_facility: Mapped[Facility | None] = relationship(
        foreign_keys=[destination_facility_id],
    )
    source_process: Mapped[IndustrialProcess | None] = relationship(
        foreign_keys=[source_process_id],
    )
    destination_process: Mapped[IndustrialProcess | None] = relationship(
        foreign_keys=[destination_process_id],
    )
    destination_application: Mapped[IndustrialApplication | None] = relationship()
    material_profile: Mapped[MaterialProfile | None] = relationship()
    organisation: Mapped[Organisation] = relationship()

    @property
    def is_potential(self) -> bool:
        return self.flow_type == "POTENTIAL_RESOURCE_FLOW"

    @property
    def is_actual_transfer(self) -> bool:
        return self.flow_type == "ACTUAL_RESOURCE_TRANSFER"

    @property
    def has_quantity(self) -> bool:
        return self.quantity is not None and self.quantity_unit is not None

    def __repr__(self) -> str:  # pragma: no cover - debug convenience
        return f"<ResourceFlow {self.flow_type} ({self.flow_status})>"


__all__ = ["ResourceFlow"]
