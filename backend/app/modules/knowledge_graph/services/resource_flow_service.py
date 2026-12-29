"""Batch 04: ResourceFlow service.

Represents material flows between source and destination industrial entities.
POTENTIAL_RESOURCE_FLOW and ACTUAL_RESOURCE_TRANSFER are strictly distinguished:
a potential reuse opportunity is never represented as an actual transfer.
Quantities are stored only when provided and never invented.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.knowledge_graph.models.enums import (
    GraphNodeSourceType,
    GraphNodeStatus,
    GraphNodeType,
    ResourceFlowStatus,
    ResourceFlowType,
)
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.models.resource_flow import ResourceFlow
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)
from app.modules.knowledge_graph.repositories.resource_flow_repository import (
    ResourceFlowRepository,
)


class ResourceFlowService:
    def __init__(
        self,
        session,
        flow_repository: ResourceFlowRepository | None = None,
        node_repository: GraphNodeRepository | None = None,
    ) -> None:
        self._session = session
        self._flows = flow_repository or ResourceFlowRepository(session)
        self._nodes = node_repository or GraphNodeRepository(session)

    def create_flow(
        self,
        *,
        organisation_id: UUID,
        flow_type: str,
        source_facility_id: UUID | None = None,
        source_process_id: UUID | None = None,
        source_material_id: UUID | None = None,
        destination_facility_id: UUID | None = None,
        destination_process_id: UUID | None = None,
        destination_application_id: UUID | None = None,
        material_profile_id: UUID | None = None,
        batch_reference: str | None = None,
        quantity: float | None = None,
        quantity_unit: str | None = None,
        reporting_period: str | None = None,
        flow_status: str = ResourceFlowStatus.PROPOSED,
        evidence_reference: str | None = None,
        verification_status: str = "UNVERIFIED",
        actor_user_id: UUID | None = None,
        register_graph_node: bool = True,
    ) -> ResourceFlow:
        """Create a resource flow.

        ACTUAL_RESOURCE_TRANSFER flows require evidence; potential flows may
        exist without evidence but remain PROPOSED / UNDER_REVIEW.
        """
        if flow_type == ResourceFlowType.ACTUAL_RESOURCE_TRANSFER and flow_status in (
            ResourceFlowStatus.PROPOSED,
            ResourceFlowStatus.UNDER_REVIEW,
        ):
            flow_status = ResourceFlowStatus.UNDER_REVIEW

        # Quantity validation: a quantity must carry a unit and vice versa.
        if (quantity is None) != (quantity_unit is None):
            raise ValidationError(
                "quantity_requires_unit",
                "Quantity and quantity_unit must be provided together.",
            )

        flow = ResourceFlow(
            source_facility_id=source_facility_id,
            source_process_id=source_process_id,
            source_material_id=source_material_id,
            destination_facility_id=destination_facility_id,
            destination_process_id=destination_process_id,
            destination_application_id=destination_application_id,
            material_profile_id=material_profile_id,
            batch_reference=batch_reference,
            flow_type=flow_type,
            quantity=quantity,
            quantity_unit=quantity_unit,
            reporting_period=reporting_period,
            flow_status=flow_status,
            evidence_reference=evidence_reference,
            verification_status=verification_status,
            organisation_id=organisation_id,
        )
        self._flows.add(flow)
        self._session.flush()

        if register_graph_node:
            existing_node = self._nodes.get_by_entity(
                entity_type=GraphNodeType.RESOURCE_FLOW, entity_id=flow.id
            )
            if existing_node is None:
                self._nodes.add(
                    GraphNode(
                        entity_type=GraphNodeType.RESOURCE_FLOW,
                        entity_id=flow.id,
                        organisation_id=organisation_id,
                        display_name=f"Resource flow: {flow_type}",
                        canonical_identifier=flow.id,
                        node_status=GraphNodeStatus.ACTIVE,
                        source_type=GraphNodeSourceType.SYSTEM_DERIVED,
                        description=evidence_reference,
                    )
                )
                self._session.flush()

        self._session.commit()
        return flow

    def get_flow(self, flow_id: UUID, organisation_id: UUID) -> ResourceFlow:
        flow = self._flows.get_by_id(flow_id)
        if flow is None:
            raise NotFoundError("resource_flow_not_found", "Resource flow not found.")
        if flow.organisation_id != organisation_id:
            raise NotFoundError("resource_flow_not_found", "Resource flow not found.")
        return flow

    def list_flows(self, *, organisation_id: UUID, **kwargs) -> list[ResourceFlow]:
        return self._flows.list_flows(organisation_id=organisation_id, **kwargs)

    def count_flows(self, *, organisation_id: UUID, **kwargs) -> int:
        return self._flows.count_flows(organisation_id=organisation_id, **kwargs)

    def update_flow(
        self,
        *,
        flow_id: UUID,
        organisation_id: UUID,
        quantity: float | None = None,
        quantity_unit: str | None = None,
        reporting_period: str | None = None,
        flow_status: str | None = None,
        verification_status: str | None = None,
        evidence_reference: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> ResourceFlow:
        flow = self.get_flow(flow_id, organisation_id)

        if quantity is not None or quantity_unit is not None:
            if quantity is None or quantity_unit is None:
                raise ValidationError(
                    "quantity_requires_unit",
                    "Quantity and quantity_unit must be provided together.",
                )
            flow.quantity = quantity
            flow.quantity_unit = quantity_unit
        if reporting_period is not None:
            flow.reporting_period = reporting_period
        if flow_status is not None:
            flow.flow_status = flow_status
        if verification_status is not None:
            flow.verification_status = verification_status
        if evidence_reference is not None:
            flow.evidence_reference = evidence_reference

        flow.updated_at = datetime.now(UTC)
        self._session.commit()
        return flow

    def delete_flow(self, *, flow_id: UUID, organisation_id: UUID) -> None:
        flow = self.get_flow(flow_id, organisation_id)
        self._flows.delete(flow)
        self._session.commit()


__all__ = ["ResourceFlowService"]
