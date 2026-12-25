"""Batch 04: ResourceFlow repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.models.resource_flow import ResourceFlow


class ResourceFlowRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, flow_id: UUID) -> ResourceFlow | None:
        return self._session.get(ResourceFlow, flow_id)

    def list_flows(
        self,
        *,
        organisation_id: UUID | None = None,
        source_facility_id: UUID | None = None,
        source_process_id: UUID | None = None,
        destination_facility_id: UUID | None = None,
        destination_process_id: UUID | None = None,
        destination_application_id: UUID | None = None,
        material_profile_id: UUID | None = None,
        flow_type: str | None = None,
        flow_status: str | None = None,
        is_potential: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ResourceFlow]:
        statement = select(ResourceFlow)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(ResourceFlow.organisation_id == organisation_id)
        if source_facility_id is not None:
            conditions.append(ResourceFlow.source_facility_id == source_facility_id)
        if source_process_id is not None:
            conditions.append(ResourceFlow.source_process_id == source_process_id)
        if destination_facility_id is not None:
            conditions.append(
                ResourceFlow.destination_facility_id == destination_facility_id
            )
        if destination_process_id is not None:
            conditions.append(
                ResourceFlow.destination_process_id == destination_process_id
            )
        if destination_application_id is not None:
            conditions.append(
                ResourceFlow.destination_application_id == destination_application_id
            )
        if material_profile_id is not None:
            conditions.append(ResourceFlow.material_profile_id == material_profile_id)
        if flow_type is not None:
            conditions.append(ResourceFlow.flow_type == flow_type)
        if flow_status is not None:
            conditions.append(ResourceFlow.flow_status == flow_status)
        if is_potential is True:
            conditions.append(ResourceFlow.flow_type == "POTENTIAL_RESOURCE_FLOW")
        elif is_potential is False:
            conditions.append(ResourceFlow.flow_type != "POTENTIAL_RESOURCE_FLOW")
        if conditions:
            statement = statement.where(*conditions)
        statement = (
            statement.order_by(ResourceFlow.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def count_flows(
        self,
        *,
        organisation_id: UUID | None = None,
        source_facility_id: UUID | None = None,
        source_process_id: UUID | None = None,
        destination_facility_id: UUID | None = None,
        destination_process_id: UUID | None = None,
        destination_application_id: UUID | None = None,
        material_profile_id: UUID | None = None,
        flow_type: str | None = None,
        flow_status: str | None = None,
        is_potential: bool | None = None,
    ) -> int:
        statement = select(func.count()).select_from(ResourceFlow)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(ResourceFlow.organisation_id == organisation_id)
        if source_facility_id is not None:
            conditions.append(ResourceFlow.source_facility_id == source_facility_id)
        if source_process_id is not None:
            conditions.append(ResourceFlow.source_process_id == source_process_id)
        if destination_facility_id is not None:
            conditions.append(
                ResourceFlow.destination_facility_id == destination_facility_id
            )
        if destination_process_id is not None:
            conditions.append(
                ResourceFlow.destination_process_id == destination_process_id
            )
        if destination_application_id is not None:
            conditions.append(
                ResourceFlow.destination_application_id == destination_application_id
            )
        if material_profile_id is not None:
            conditions.append(ResourceFlow.material_profile_id == material_profile_id)
        if flow_type is not None:
            conditions.append(ResourceFlow.flow_type == flow_type)
        if flow_status is not None:
            conditions.append(ResourceFlow.flow_status == flow_status)
        if is_potential is True:
            conditions.append(ResourceFlow.flow_type == "POTENTIAL_RESOURCE_FLOW")
        elif is_potential is False:
            conditions.append(ResourceFlow.flow_type != "POTENTIAL_RESOURCE_FLOW")
        if conditions:
            statement = statement.where(*conditions)
        return int(self._session.scalar(statement) or 0)

    def add(self, flow: ResourceFlow) -> ResourceFlow:
        self._session.add(flow)
        self._session.flush()
        return flow

    def delete(self, flow: ResourceFlow) -> None:
        self._session.delete(flow)
        self._session.flush()
