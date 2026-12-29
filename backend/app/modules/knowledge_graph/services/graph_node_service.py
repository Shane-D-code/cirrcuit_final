"""Batch 04: GraphNode service.

Domain operations for registering and resolving graph nodes.  Node identity is
stable: one node per (entity_type, entity_id) pair, scoped by organisation
(or global when organisation_id is NULL).
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.knowledge_graph.models.enums import (
    GraphNodeSourceType,
    GraphNodeStatus,
)
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)


class GraphNodeService:
    def __init__(
        self,
        session,
        node_repository: GraphNodeRepository | None = None,
    ) -> None:
        self._session = session
        self._nodes = node_repository or GraphNodeRepository(session)

    def register_node(
        self,
        *,
        entity_type: str,
        entity_id: UUID,
        display_name: str,
        organisation_id: UUID | None = None,
        canonical_identifier: str | None = None,
        node_status: str = GraphNodeStatus.ACTIVE,
        source_type: str | None = GraphNodeSourceType.SYSTEM_DERIVED,
        description: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> GraphNode:
        """Register a graph node for a domain entity.

        Raises ConflictError if a node already exists for the same
        (entity_type, entity_id) pair.
        """
        existing = self._nodes.get_by_entity(
            entity_type=entity_type, entity_id=entity_id
        )
        if existing is not None:
            raise ConflictError(
                "graph_node_already_exists",
                "A graph node already exists for this entity.",
                details={
                    "entity_type": entity_type,
                    "entity_id": str(entity_id),
                    "existing_node_id": str(existing.id),
                },
            )

        node = GraphNode(
            entity_type=entity_type,
            entity_id=entity_id,
            organisation_id=organisation_id,
            display_name=display_name,
            canonical_identifier=canonical_identifier,
            node_status=node_status,
            source_type=source_type,
            description=description,
        )
        self._nodes.add(node)
        self._session.flush()

        self._record_review_event(
            action="CREATED",
            entity_type="graph_node",
            entity_id=node.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
            metadata={
                "entity_type": entity_type,
                "entity_id": str(entity_id),
                "display_name": display_name,
            },
        )
        return node

    def get_or_register_node(
        self,
        *,
        entity_type: str,
        entity_id: UUID,
        display_name: str,
        organisation_id: UUID | None = None,
        canonical_identifier: str | None = None,
        node_status: str = GraphNodeStatus.ACTIVE,
        source_type: str | None = GraphNodeSourceType.SYSTEM_DERIVED,
        description: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> GraphNode:
        """Return the existing node, or register a new one."""
        existing = self._nodes.get_by_entity(
            entity_type=entity_type, entity_id=entity_id
        )
        if existing is not None:
            return existing
        return self.register_node(
            entity_type=entity_type,
            entity_id=entity_id,
            display_name=display_name,
            organisation_id=organisation_id,
            canonical_identifier=canonical_identifier,
            node_status=node_status,
            source_type=source_type,
            description=description,
            actor_user_id=actor_user_id,
        )

    def get_node(self, node_id: UUID, organisation_id: UUID | None = None) -> GraphNode:
        node = self._nodes.get_by_id(node_id)
        if node is None:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        # Organisation-scoped nodes are visible only to their owning org.
        # Global reference nodes (organisation_id is None) are visible to all.
        if (
            node.organisation_id is not None
            and organisation_id is not None
            and node.organisation_id != organisation_id
        ):
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        return node

    def list_nodes(self, **kwargs) -> list[GraphNode]:
        return self._nodes.list_nodes(**kwargs)

    def count_nodes(self, **kwargs) -> int:
        return self._nodes.count_nodes(**kwargs)

    def update_node(
        self,
        *,
        node_id: UUID,
        organisation_id: UUID,
        display_name: str | None = None,
        canonical_identifier: str | None = None,
        node_status: str | None = None,
        source_type: str | None = None,
        description: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> GraphNode:
        node = self.get_node(node_id)
        self._enforce_organisation(node, organisation_id)

        changed_fields: list[str] = []
        if display_name is not None:
            node.display_name = display_name
            changed_fields.append("display_name")
        if canonical_identifier is not None:
            node.canonical_identifier = canonical_identifier
            changed_fields.append("canonical_identifier")
        if node_status is not None:
            node.node_status = node_status
            changed_fields.append("node_status")
        if source_type is not None:
            node.source_type = source_type
            changed_fields.append("source_type")
        if description is not None:
            node.description = description
            changed_fields.append("description")

        if changed_fields:
            node.updated_at = datetime.now(UTC)
            self._session.flush()
            self._record_review_event(
                action="UPDATED",
                entity_type="graph_node",
                entity_id=node.id,
                organisation_id=organisation_id,
                actor_user_id=actor_user_id,
                metadata={"fields": changed_fields},
            )
        return node

    def retire_node(
        self, *, node_id: UUID, organisation_id: UUID, actor_user_id: UUID | None = None
    ) -> GraphNode:
        node = self.get_node(node_id)
        self._enforce_organisation(node, organisation_id)
        node.node_status = GraphNodeStatus.RETIRED
        node.updated_at = datetime.now(UTC)
        self._session.flush()
        self._record_review_event(
            action="RETIRED",
            entity_type="graph_node",
            entity_id=node.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
        )
        return node

    def _enforce_organisation(self, node: GraphNode, organisation_id: UUID) -> None:
        if node.organisation_id is not None and node.organisation_id != organisation_id:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        # Global reference nodes cannot be modified by organisation actors.
        if node.organisation_id is None:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")

    def _record_review_event(
        self,
        *,
        action: str,
        entity_type: str,
        entity_id: UUID,
        organisation_id: UUID | None,
        actor_user_id: UUID | None,
        metadata: dict | None = None,
    ) -> None:
        from app.modules.knowledge_graph.models.graph_review_event import (
            GraphReviewEvent,
        )

        event = GraphReviewEvent(
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            event_metadata=metadata or {},
        )
        self._session.add(event)
        self._session.commit()


__all__ = ["GraphNodeService"]
