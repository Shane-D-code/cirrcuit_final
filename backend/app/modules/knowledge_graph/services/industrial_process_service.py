"""Batch 04: IndustrialProcess service.

Manages manufacturing / treatment / recovery processes operated at a facility.
Processes are versioned: changing a process creates a new version and
preserves historical material-generation relationships.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.core.exceptions import NotFoundError
from app.modules.knowledge_graph.models.enums import (
    GraphNodeSourceType,
    GraphNodeStatus,
    GraphNodeType,
    IndustrialProcessStatus,
)
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.models.industrial_process import (
    IndustrialProcess,
    IndustrialProcessVersion,
)
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)
from app.modules.knowledge_graph.repositories.industrial_process_repository import (
    IndustrialProcessRepository,
)


class IndustrialProcessService:
    def __init__(
        self,
        session,
        process_repository: IndustrialProcessRepository | None = None,
        node_repository: GraphNodeRepository | None = None,
    ) -> None:
        self._session = session
        self._processes = process_repository or IndustrialProcessRepository(session)
        self._nodes = node_repository or GraphNodeRepository(session)

    def create_process(
        self,
        *,
        organisation_id: UUID,
        facility_id: UUID,
        process_code: str,
        process_name: str,
        process_category: str | None = None,
        description: str | None = None,
        industrial_sector: str | None = None,
        status: str = IndustrialProcessStatus.ACTIVE,
        process_version: str = "1.0",
        evidence_reference: str | None = None,
        actor_user_id: UUID | None = None,
        register_graph_node: bool = True,
    ) -> IndustrialProcess:
        """Create a process at a facility and register a graph node."""
        process = IndustrialProcess(
            process_code=process_code,
            process_name=process_name,
            process_category=process_category,
            description=description,
            industrial_sector=industrial_sector,
            facility_id=facility_id,
            organisation_id=organisation_id,
            status=status,
            process_version=process_version,
            evidence_reference=evidence_reference,
        )
        self._processes.add(process)
        self._session.flush()

        if register_graph_node:
            existing_node = self._nodes.get_by_entity(
                entity_type=GraphNodeType.INDUSTRIAL_PROCESS, entity_id=process.id
            )
            if existing_node is None:
                self._nodes.add(
                    GraphNode(
                        entity_type=GraphNodeType.INDUSTRIAL_PROCESS,
                        entity_id=process.id,
                        organisation_id=organisation_id,
                        display_name=process.process_name,
                        canonical_identifier=process.process_code,
                        node_status=GraphNodeStatus.ACTIVE,
                        source_type=GraphNodeSourceType.USER_ENTERED,
                        description=process.description,
                    )
                )
                self._session.flush()

        self._record_version(
            process=process,
            version_number=1,
            actor_user_id=actor_user_id,
        )
        self._session.commit()
        return process

    def get_process(self, process_id: UUID, organisation_id: UUID) -> IndustrialProcess:
        process = self._processes.get_by_id(process_id)
        if process is None:
            raise NotFoundError("process_not_found", "Industrial process not found.")
        if process.organisation_id != organisation_id:
            raise NotFoundError("process_not_found", "Industrial process not found.")
        return process

    def list_processes(
        self, *, organisation_id: UUID, **kwargs
    ) -> list[IndustrialProcess]:
        return self._processes.list_processes(organisation_id=organisation_id, **kwargs)

    def count_processes(self, *, organisation_id: UUID, **kwargs) -> int:
        return self._processes.count_processes(
            organisation_id=organisation_id, **kwargs
        )

    def update_process(
        self,
        *,
        process_id: UUID,
        organisation_id: UUID,
        process_code: str | None = None,
        process_name: str | None = None,
        process_category: str | None = None,
        description: str | None = None,
        industrial_sector: str | None = None,
        status: str | None = None,
        process_version: str | None = None,
        evidence_reference: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> IndustrialProcess:
        process = self.get_process(process_id, organisation_id)

        changed_fields: list[str] = []
        fields = {
            "process_code": process_code,
            "process_name": process_name,
            "process_category": process_category,
            "description": description,
            "industrial_sector": industrial_sector,
            "status": status,
            "process_version": process_version,
            "evidence_reference": evidence_reference,
        }
        for field, value in fields.items():
            if value is not None:
                setattr(process, field, value)
                changed_fields.append(field)

        if changed_fields:
            process.updated_at = datetime.now(UTC)
            self._session.flush()

            node = self._nodes.get_by_entity(
                entity_type=GraphNodeType.INDUSTRIAL_PROCESS, entity_id=process.id
            )
            if node is not None:
                if process_name is not None:
                    node.display_name = process_name
                if process_code is not None:
                    node.canonical_identifier = process_code
                if description is not None:
                    node.description = description
                node.updated_at = datetime.now(UTC)
            self._session.commit()

        return process

    def delete_process(self, *, process_id: UUID, organisation_id: UUID) -> None:
        process = self.get_process(process_id, organisation_id)
        self._processes.delete(process)
        self._session.commit()

    def _record_version(
        self,
        *,
        process: IndustrialProcess,
        version_number: int,
        actor_user_id: UUID | None,
    ) -> IndustrialProcessVersion:
        version = IndustrialProcessVersion(
            industrial_process_id=process.id,
            version_number=version_number,
            process_code=process.process_code,
            process_name=process.process_name,
            process_category=process.process_category,
            description=process.description,
            industrial_sector=process.industrial_sector,
            status=process.status,
            process_version=process.process_version,
            evidence_reference=process.evidence_reference,
            superseded_by_user_id=actor_user_id,
        )
        self._processes.add_version(version)
        self._session.flush()
        return version


__all__ = ["IndustrialProcessService"]
