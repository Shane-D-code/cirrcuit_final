"""Batch 04: ResourceFlow schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge_graph.models.enums import (
    ResourceFlowStatus,
    ResourceFlowType,
)


class ResourceFlowBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_facility_id: UUID | None = None
    source_process_id: UUID | None = None
    source_material_id: UUID | None = None
    destination_facility_id: UUID | None = None
    destination_process_id: UUID | None = None
    destination_application_id: UUID | None = None
    material_profile_id: UUID | None = None
    batch_reference: str | None = Field(default=None, max_length=128)
    flow_type: Literal["MATERIAL_INPUT", "PRODUCT_OUTPUT", "WASTE_OUTPUT", "BYPRODUCT_OUTPUT", "RECOVERED_RESOURCE", "POTENTIAL_RESOURCE_FLOW", "ACTUAL_RESOURCE_TRANSFER"]
    quantity: float | None = None
    quantity_unit: str | None = Field(default=None, max_length=64)
    reporting_period: str | None = Field(default=None, max_length=64)
    flow_status: Literal["PROPOSED", "UNDER_REVIEW", "VERIFIED", "REJECTED", "EXPIRED", "RETIRED"] = Field(
        default=ResourceFlowStatus.PROPOSED, max_length=32
    )
    evidence_reference: str | None = Field(default=None, max_length=255)
    verification_status: Literal["UNVERIFIED", "VERIFIED"] = Field(
        default="UNVERIFIED", max_length=32
    )


class ResourceFlowCreate(ResourceFlowBase):
    model_config = ConfigDict(extra="forbid")


class ResourceFlowUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: float | None = None
    quantity_unit: str | None = Field(default=None, max_length=64)
    reporting_period: str | None = Field(default=None, max_length=64)
    flow_status: Literal["PROPOSED", "UNDER_REVIEW", "VERIFIED", "REJECTED", "EXPIRED", "RETIRED"] | None = Field(
        default=None, max_length=32
    )
    verification_status: Literal["UNVERIFIED", "VERIFIED"] | None = Field(
        default=None, max_length=32
    )
    evidence_reference: str | None = Field(default=None, max_length=255)


class ResourceFlowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_facility_id: UUID | None
    source_process_id: UUID | None
    source_material_id: UUID | None
    destination_facility_id: UUID | None
    destination_process_id: UUID | None
    destination_application_id: UUID | None
    material_profile_id: UUID | None
    batch_reference: str | None
    flow_type: str
    quantity: float | None
    quantity_unit: str | None
    reporting_period: str | None
    flow_status: str
    evidence_reference: str | None
    verification_status: str
    organisation_id: UUID
    created_at: datetime
    updated_at: datetime

    @property
    def is_potential(self) -> bool:
        return self.flow_type == ResourceFlowType.POTENTIAL_RESOURCE_FLOW

    @property
    def is_actual_transfer(self) -> bool:
        return self.flow_type == ResourceFlowType.ACTUAL_RESOURCE_TRANSFER

    @property
    def has_quantity(self) -> bool:
        return self.quantity is not None and self.quantity_unit is not None


class FlowTypeOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str
    label: str
    is_potential: bool


__all__ = [
    "FlowTypeOption",
    "ResourceFlowBase",
    "ResourceFlowCreate",
    "ResourceFlowRead",
    "ResourceFlowUpdate",
]
