"""Batch 04: Facility service.

Creates and manages facilities and links them to the knowledge graph as
FACILITY nodes.  Facility data quality is explicit: user-entered,
document-extracted, independently verified and inferred information are
tracked separately and never silently promoted.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.core.exceptions import NotFoundError
from app.modules.knowledge_graph.models.enums import (
    FacilityDataSource,
    FacilityStatus,
    FacilityVerificationStatus,
    GraphNodeSourceType,
    GraphNodeStatus,
    GraphNodeType,
)
from app.modules.knowledge_graph.models.facility import Facility
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.repositories.facility_repository import (
    FacilityRepository,
)
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)


class FacilityService:
    def __init__(
        self,
        session,
        facility_repository: FacilityRepository | None = None,
        node_repository: GraphNodeRepository | None = None,
    ) -> None:
        self._session = session
        self._facilities = facility_repository or FacilityRepository(session)
        self._nodes = node_repository or GraphNodeRepository(session)

    def create_facility(
        self,
        *,
        organisation_id: UUID,
        name: str,
        facility_type: str | None = None,
        industrial_sector: str | None = None,
        address: str | None = None,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        description: str | None = None,
        verification_status: str = FacilityVerificationStatus.UNVERIFIED,
        data_source: str = FacilityDataSource.USER_ENTERED,
        status: str = FacilityStatus.ACTIVE,
        actor_user_id: UUID | None = None,
        register_graph_node: bool = True,
    ) -> Facility:
        """Create a facility and optionally register a matching graph node."""
        facility = Facility(
            organisation_id=organisation_id,
            name=name,
            facility_type=facility_type,
            industrial_sector=industrial_sector,
            address=address,
            country=country,
            state=state,
            city=city,
            latitude=latitude,
            longitude=longitude,
            status=status,
            description=description,
            verification_status=verification_status,
            data_source=data_source,
        )
        self._facilities.add(facility)
        self._session.flush()

        if register_graph_node:
            existing_node = self._nodes.get_by_entity(
                entity_type=GraphNodeType.FACILITY, entity_id=facility.id
            )
            if existing_node is None:
                self._nodes.add(
                    GraphNode(
                        entity_type=GraphNodeType.FACILITY,
                        entity_id=facility.id,
                        organisation_id=organisation_id,
                        display_name=facility.name,
                        canonical_identifier=facility.name,
                        node_status=GraphNodeStatus.ACTIVE,
                        source_type=(
                            GraphNodeSourceType.DOCUMENT_EXTRACTED
                            if data_source == FacilityDataSource.DOCUMENT_EXTRACTED
                            else GraphNodeSourceType.USER_ENTERED
                        ),
                        description=facility.description,
                    )
                )
                self._session.flush()

        from app.core.realtime import emit_outbox_and_realtime

        emit_outbox_and_realtime(
            self._session,
            organisation_id=organisation_id,
            event_type="facility.created",
            aggregate_type="facility",
            aggregate_id=facility.id,
            payload={"facility_id": str(facility.id), "name": facility.name},
        )
        self._session.commit()
        return facility

    def get_facility(self, facility_id: UUID, organisation_id: UUID) -> Facility:
        facility = self._facilities.get_by_id(facility_id)
        if facility is None:
            raise NotFoundError("facility_not_found", "Facility not found.")
        if facility.organisation_id != organisation_id:
            raise NotFoundError("facility_not_found", "Facility not found.")
        return facility

    def list_facilities(self, *, organisation_id: UUID, **kwargs) -> list[Facility]:
        return self._facilities.list_facilities(
            organisation_id=organisation_id, **kwargs
        )

    def count_facilities(self, *, organisation_id: UUID, **kwargs) -> int:
        return self._facilities.count_facilities(
            organisation_id=organisation_id, **kwargs
        )

    def update_facility(
        self,
        *,
        facility_id: UUID,
        organisation_id: UUID,
        name: str | None = None,
        facility_type: str | None = None,
        industrial_sector: str | None = None,
        address: str | None = None,
        country: str | None = None,
        state: str | None = None,
        city: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        status: str | None = None,
        description: str | None = None,
        verification_status: str | None = None,
        data_source: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> Facility:
        facility = self.get_facility(facility_id, organisation_id)

        changed_fields: list[str] = []
        fields = {
            "name": name,
            "facility_type": facility_type,
            "industrial_sector": industrial_sector,
            "address": address,
            "country": country,
            "state": state,
            "city": city,
            "latitude": latitude,
            "longitude": longitude,
            "status": status,
            "description": description,
            "verification_status": verification_status,
            "data_source": data_source,
        }
        for field, value in fields.items():
            if value is not None:
                setattr(facility, field, value)
                changed_fields.append(field)

        if changed_fields:
            facility.updated_at = datetime.now(UTC)
            self._session.flush()

            # Keep the graph node display name in sync.
            node = self._nodes.get_by_entity(
                entity_type=GraphNodeType.FACILITY, entity_id=facility.id
            )
            if node is not None:
                if name is not None:
                    node.display_name = name
                if description is not None:
                    node.description = description
                node.updated_at = datetime.now(UTC)
            from app.core.realtime import emit_outbox_and_realtime

            emit_outbox_and_realtime(
                self._session,
                organisation_id=organisation_id,
                event_type="facility.updated",
                aggregate_type="facility",
                aggregate_id=facility.id,
                payload={
                    "facility_id": str(facility.id),
                    "changed_fields": changed_fields,
                },
            )
            self._session.commit()

        return facility

    def delete_facility(self, *, facility_id: UUID, organisation_id: UUID) -> None:
        facility = self.get_facility(facility_id, organisation_id)
        self._facilities.delete(facility)
        self._session.commit()

    def set_verification(
        self,
        *,
        facility_id: UUID,
        organisation_id: UUID,
        verification_status: str,
        actor_user_id: UUID | None = None,
    ) -> Facility:
        facility = self.get_facility(facility_id, organisation_id)
        facility.verification_status = verification_status
        facility.updated_at = datetime.now(UTC)
        from app.core.realtime import emit_outbox_and_realtime

        emit_outbox_and_realtime(
            self._session,
            organisation_id=organisation_id,
            event_type="facility.created",
            aggregate_type="facility",
            aggregate_id=facility.id,
            payload={"facility_id": str(facility.id), "name": facility.name},
        )
        self._session.commit()
        return facility


__all__ = ["FacilityService"]
