"""Batch 04: GraphNode repository.

Repository for the knowledge-graph node registry.  All queries are
organisation-scoped unless the node is a global reference
(organisation_id IS NULL).
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.models.graph_node import GraphNode


class GraphNodeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, node_id: UUID) -> GraphNode | None:
        return self._session.get(GraphNode, node_id)

    def get_by_entity(self, *, entity_type: str, entity_id: UUID) -> GraphNode | None:
        """Return the graph node for a domain entity, if registered."""
        return self._session.scalar(
            select(GraphNode).where(
                GraphNode.entity_type == entity_type,
                GraphNode.entity_id == entity_id,
            )
        )

    def exists_for_entity(self, *, entity_type: str, entity_id: UUID) -> bool:
        return (
            self._session.scalar(
                select(GraphNode.id).where(
                    GraphNode.entity_type == entity_type,
                    GraphNode.entity_id == entity_id,
                )
            )
            is not None
        )

    def list_nodes(
        self,
        *,
        organisation_id: UUID | None = None,
        entity_type: str | None = None,
        node_status: str | None = None,
        source_type: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
        include_global: bool = True,
    ) -> list[GraphNode]:
        statement = select(GraphNode)
        conditions: list[Any] = []

        if organisation_id is not None:
            # Organisation-scoped nodes plus global reference nodes.
            conditions.append(
                or_(
                    GraphNode.organisation_id == organisation_id,
                    GraphNode.organisation_id.is_(None) if include_global else False,
                )
            )
        if entity_type is not None:
            conditions.append(GraphNode.entity_type == entity_type)
        if node_status is not None:
            conditions.append(GraphNode.node_status == node_status)
        if source_type is not None:
            conditions.append(GraphNode.source_type == source_type)
        if search:
            like = f"%{search}%"
            conditions.append(GraphNode.display_name.ilike(like))

        if conditions:
            statement = statement.where(*conditions)

        statement = statement.order_by(GraphNode.created_at.desc())
        statement = statement.limit(limit).offset(offset)
        return list(self._session.scalars(statement).all())

    def count_nodes(
        self,
        *,
        organisation_id: UUID | None = None,
        entity_type: str | None = None,
        node_status: str | None = None,
        source_type: str | None = None,
        search: str | None = None,
        include_global: bool = True,
    ) -> int:
        statement = select(func.count()).select_from(GraphNode)
        conditions: list[Any] = []

        if organisation_id is not None:
            conditions.append(
                or_(
                    GraphNode.organisation_id == organisation_id,
                    GraphNode.organisation_id.is_(None) if include_global else False,
                )
            )
        if entity_type is not None:
            conditions.append(GraphNode.entity_type == entity_type)
        if node_status is not None:
            conditions.append(GraphNode.node_status == node_status)
        if source_type is not None:
            conditions.append(GraphNode.source_type == source_type)
        if search:
            like = f"%{search}%"
            conditions.append(GraphNode.display_name.ilike(like))

        if conditions:
            statement = statement.where(*conditions)
        return int(self._session.scalar(statement) or 0)

    def add(self, node: GraphNode) -> GraphNode:
        self._session.add(node)
        self._session.flush()
        return node

    def delete(self, node: GraphNode) -> None:
        self._session.delete(node)
        self._session.flush()
