"""Batch 04: Graph traversal service.

Bounded, organisation-scoped traversal of the knowledge graph.  Traversal is
implemented as an iterative breadth-first search capped at a strict maximum
depth, with visited-node tracking to prevent cycles.  Only relationships
visible to the requesting organisation are traversed.  Raw SQL is never
exposed to clients; callers receive structured traversal results.
"""

from __future__ import annotations

from collections import deque
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.models.graph_relationship import GraphRelationship
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)
from app.modules.knowledge_graph.repositories.graph_relationship_repository import (
    GraphRelationshipRepository,
)

# Hard ceiling on traversal depth to prevent unbounded graph expansion.
MAX_TRAVERSAL_DEPTH = 10
DEFAULT_MAX_DEPTH = 2
MAX_NODES_PER_LEVEL = 200


class TraversalEdge:
    __slots__ = (
        "depth",
        "evidence_reference",
        "relationship_id",
        "relationship_status",
        "relationship_type",
        "source_node_id",
        "target_node_id",
        "verification_status",
    )

    def __init__(
        self,
        *,
        relationship_id: UUID,
        source_node_id: UUID,
        target_node_id: UUID,
        relationship_type: str,
        relationship_status: str,
        verification_status: str,
        depth: int,
        evidence_reference: UUID | None,
    ) -> None:
        self.relationship_id = relationship_id
        self.source_node_id = source_node_id
        self.target_node_id = target_node_id
        self.relationship_type = relationship_type
        self.relationship_status = relationship_status
        self.verification_status = verification_status
        self.depth = depth
        self.evidence_reference = evidence_reference

    def to_dict(self) -> dict[str, Any]:
        return {
            "relationship_id": str(self.relationship_id),
            "source_node_id": str(self.source_node_id),
            "target_node_id": str(self.target_node_id),
            "relationship_type": self.relationship_type,
            "relationship_status": self.relationship_status,
            "verification_status": self.verification_status,
            "depth": self.depth,
            "evidence_reference": (
                str(self.evidence_reference) if self.evidence_reference else None
            ),
        }


class TraversalNode:
    __slots__ = (
        "depth",
        "display_name",
        "entity_id",
        "entity_type",
        "is_global",
        "node_id",
        "node_status",
        "organisation_id",
        "source_type",
    )

    def __init__(
        self,
        *,
        node_id: UUID,
        entity_type: str,
        entity_id: UUID,
        display_name: str,
        node_status: str,
        source_type: str | None,
        organisation_id: UUID | None,
        depth: int,
    ) -> None:
        self.node_id = node_id
        self.entity_type = entity_type
        self.entity_id = entity_id
        self.display_name = display_name
        self.node_status = node_status
        self.source_type = source_type
        self.organisation_id = organisation_id
        self.depth = depth
        self.is_global = organisation_id is None

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": str(self.node_id),
            "entity_type": self.entity_type,
            "entity_id": str(self.entity_id),
            "display_name": self.display_name,
            "node_status": self.node_status,
            "source_type": self.source_type,
            "organisation_id": (
                str(self.organisation_id) if self.organisation_id else None
            ),
            "depth": self.depth,
            "is_global": self.is_global,
        }


class TraversalResult:
    def __init__(
        self,
        *,
        starting_node: TraversalNode,
        nodes: list[TraversalNode],
        edges: list[TraversalEdge],
        max_depth: int,
    ) -> None:
        self.starting_node = starting_node
        self.nodes = nodes
        self.edges = edges
        self.max_depth = max_depth

    def to_dict(self) -> dict[str, Any]:
        return {
            "starting_node": self.starting_node.to_dict(),
            "nodes": [node.to_dict() for node in self.nodes],
            "relationships": [edge.to_dict() for edge in self.edges],
            "max_depth": self.max_depth,
            "node_count": len(self.nodes),
            "relationship_count": len(self.edges),
        }


class GraphTraversalService:
    def __init__(
        self,
        session,
        node_repository: GraphNodeRepository | None = None,
        relationship_repository: GraphRelationshipRepository | None = None,
    ) -> None:
        self._session = session
        self._nodes = node_repository or GraphNodeRepository(session)
        self._relationships = relationship_repository or GraphRelationshipRepository(
            session
        )

    def traverse(
        self,
        *,
        start_node_id: UUID,
        organisation_id: UUID,
        direction: str = "outgoing",
        max_depth: int = DEFAULT_MAX_DEPTH,
        node_types: list[str] | None = None,
        relationship_types: list[str] | None = None,
        relationship_statuses: list[str] | None = None,
        verification_statuses: list[str] | None = None,
        include_global: bool = True,
    ) -> TraversalResult:
        """Bounded traversal from a starting node.

        Only relationships visible to ``organisation_id`` are traversed.  Global
        reference nodes (organisation_id IS NULL) are included when
        ``include_global`` is true.  Depth is capped at MAX_TRAVERSAL_DEPTH and
        cycles are prevented by tracking visited nodes.
        """
        if max_depth < 1:
            raise ValidationError("invalid_max_depth", "max_depth must be at least 1.")
        max_depth = min(max_depth, MAX_TRAVERSAL_DEPTH)
        if direction not in ("outgoing", "incoming", "both"):
            raise ValidationError(
                "invalid_direction",
                "direction must be 'outgoing', 'incoming' or 'both'.",
            )

        start_node = self._nodes.get_by_id(start_node_id)
        if start_node is None:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        self._enforce_node_access(start_node, organisation_id, include_global)

        node_types_set = set(node_types) if node_types else None
        relationship_types_set = set(relationship_types) if relationship_types else None
        relationship_statuses_set = (
            set(relationship_statuses) if relationship_statuses else None
        )
        verification_statuses_set = (
            set(verification_statuses) if verification_statuses else None
        )

        visited_nodes: set[UUID] = {start_node_id}
        visited_edges: set[UUID] = set()
        nodes_by_depth: dict[UUID, int] = {start_node_id: 0}
        edges: list[TraversalEdge] = []

        # BFS frontier: (node_id, depth)
        frontier: deque[tuple[UUID, int]] = deque([(start_node_id, 0)])

        while frontier:
            current_id, current_depth = frontier.popleft()
            if current_depth >= max_depth:
                continue

            relationships = self._fetch_level_relationships(
                current_id,
                organisation_id,
                direction,
                relationship_types_set,
                relationship_statuses_set,
                verification_statuses_set,
                limit=MAX_NODES_PER_LEVEL,
            )

            for rel in relationships:
                if rel.id in visited_edges:
                    continue
                visited_edges.add(rel.id)
                edges.append(
                    TraversalEdge(
                        relationship_id=rel.id,
                        source_node_id=rel.source_node_id,
                        target_node_id=rel.target_node_id,
                        relationship_type=rel.relationship_type,
                        relationship_status=rel.relationship_status,
                        verification_status=rel.verification_status,
                        depth=current_depth + 1,
                        evidence_reference=rel.evidence_reference,
                    )
                )

                target_id = (
                    rel.target_node_id
                    if direction in ("outgoing", "both")
                    else rel.source_node_id
                )

                # For "both" direction, the neighbour is the node that isn't the current one.
                if direction == "both":
                    neighbour_id = (
                        rel.target_node_id
                        if rel.source_node_id == current_id
                        else rel.source_node_id
                    )
                else:
                    neighbour_id = target_id

                if neighbour_id in visited_nodes:
                    continue

                neighbour = self._nodes.get_by_id(neighbour_id)
                if neighbour is None:
                    continue
                if not self._node_accessible(
                    neighbour, organisation_id, include_global
                ):
                    continue
                if (
                    node_types_set is not None
                    and neighbour.entity_type not in node_types_set
                ):
                    continue

                visited_nodes.add(neighbour_id)
                nodes_by_depth[neighbour_id] = current_depth + 1
                frontier.append((neighbour_id, current_depth + 1))

        # Build node objects for all visited nodes (excluding start which is handled separately).
        node_ids = [nid for nid in visited_nodes if nid != start_node_id]
        node_map: dict[UUID, GraphNode] = {}
        if node_ids:
            from sqlalchemy import select

            rows = (
                self._session.execute(
                    select(GraphNode).where(GraphNode.id.in_(node_ids))
                )
                .scalars()
                .all()
            )
            node_map = {row.id: row for row in rows}

        nodes: list[TraversalNode] = []
        for nid in node_ids:
            node = node_map.get(nid)
            if node is None:
                continue
            nodes.append(
                TraversalNode(
                    node_id=node.id,
                    entity_type=node.entity_type,
                    entity_id=node.entity_id,
                    display_name=node.display_name,
                    node_status=node.node_status,
                    source_type=node.source_type,
                    organisation_id=node.organisation_id,
                    depth=nodes_by_depth.get(nid, 0),
                )
            )

        # Sort nodes by depth for stable output.
        nodes.sort(key=lambda n: (n.depth, n.display_name))

        return TraversalResult(
            starting_node=TraversalNode(
                node_id=start_node.id,
                entity_type=start_node.entity_type,
                entity_id=start_node.entity_id,
                display_name=start_node.display_name,
                node_status=start_node.node_status,
                source_type=start_node.source_type,
                organisation_id=start_node.organisation_id,
                depth=0,
            ),
            nodes=nodes,
            edges=edges,
            max_depth=max_depth,
        )

    def _fetch_level_relationships(
        self,
        node_id: UUID,
        organisation_id: UUID,
        direction: str,
        relationship_types: set[str] | None,
        relationship_statuses: set[str] | None,
        verification_statuses: set[str] | None,
        limit: int,
    ) -> list[GraphRelationship]:
        if direction == "outgoing":
            rels = self._relationships.outgoing(
                node_id=node_id,
                organisation_id=organisation_id,
                limit=limit,
                offset=0,
            )
        elif direction == "incoming":
            rels = self._relationships.incoming(
                node_id=node_id,
                organisation_id=organisation_id,
                limit=limit,
                offset=0,
            )
        else:
            rels = list(
                self._relationships.outgoing(
                    node_id=node_id,
                    organisation_id=organisation_id,
                    limit=limit,
                    offset=0,
                )
            ) + list(
                self._relationships.incoming(
                    node_id=node_id,
                    organisation_id=organisation_id,
                    limit=limit,
                    offset=0,
                )
            )

        filtered: list[GraphRelationship] = []
        for rel in rels:
            if (
                relationship_types is not None
                and rel.relationship_type not in relationship_types
            ):
                continue
            if (
                relationship_statuses is not None
                and rel.relationship_status not in relationship_statuses
            ):
                continue
            if (
                verification_statuses is not None
                and rel.verification_status not in verification_statuses
            ):
                continue
            filtered.append(rel)
        return filtered

    def get_connections(
        self,
        *,
        node_id: UUID,
        organisation_id: UUID,
        direction: str = "outgoing",
        relationship_type: str | None = None,
        relationship_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphRelationship]:
        """One-hop connections from a node (bounded, organisation-scoped)."""
        node = self._nodes.get_by_id(node_id)
        if node is None:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        self._enforce_node_access(node, organisation_id, include_global=True)

        if direction == "outgoing":
            return self._relationships.outgoing(
                node_id=node_id,
                organisation_id=organisation_id,
                relationship_status=relationship_status,
                limit=limit,
                offset=offset,
            )
        if direction == "incoming":
            return self._relationships.incoming(
                node_id=node_id,
                organisation_id=organisation_id,
                relationship_status=relationship_status,
                limit=limit,
                offset=offset,
            )
        # both directions
        outgoing = self._relationships.outgoing(
            node_id=node_id,
            organisation_id=organisation_id,
            relationship_status=relationship_status,
            limit=limit,
            offset=offset,
        )
        incoming = self._relationships.incoming(
            node_id=node_id,
            organisation_id=organisation_id,
            relationship_status=relationship_status,
            limit=limit,
            offset=offset,
        )
        return outgoing + incoming

    def get_evidence_for_node(
        self,
        *,
        node_id: UUID,
        organisation_id: UUID,
    ) -> list[dict[str, Any]]:
        """Evidence relationships supporting a node (SUPPORTED_BY edges)."""
        node = self._nodes.get_by_id(node_id)
        if node is None:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        self._enforce_node_access(node, organisation_id, include_global=True)

        relationships = self._relationships.list_relationships(
            organisation_id=organisation_id,
            target_node_id=node_id,
            relationship_type="SUPPORTED_BY",
            limit=100,
            offset=0,
        )
        return [
            {
                "relationship_id": str(r.id),
                "source_node_id": str(r.source_node_id),
                "relationship_type": r.relationship_type,
                "relationship_status": r.relationship_status,
                "verification_status": r.verification_status,
                "evidence_reference": (
                    str(r.evidence_reference) if r.evidence_reference else None
                ),
            }
            for r in relationships
        ]

    # ------------------------------------------------------------------
    # Access control helpers
    # ------------------------------------------------------------------
    def _enforce_node_access(
        self, node: GraphNode, organisation_id: UUID, include_global: bool
    ) -> None:
        if node.organisation_id is not None and node.organisation_id != organisation_id:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")
        if not include_global and node.organisation_id is None:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")

    def _node_accessible(
        self, node: GraphNode, organisation_id: UUID, include_global: bool
    ) -> bool:
        return not (
            (
                node.organisation_id is not None
                and node.organisation_id != organisation_id
            )
            or (not include_global and node.organisation_id is None)
        )


__all__ = ["GraphTraversalService", "TraversalEdge", "TraversalNode", "TraversalResult"]
