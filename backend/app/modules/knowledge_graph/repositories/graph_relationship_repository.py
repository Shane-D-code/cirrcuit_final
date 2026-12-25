"""Batch 04: GraphRelationship repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.models.graph_relationship import GraphRelationship


class GraphRelationshipRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, relationship_id: UUID) -> GraphRelationship | None:
        return self._session.get(GraphRelationship, relationship_id)

    def get_between(
        self,
        *,
        source_node_id: UUID,
        target_node_id: UUID,
    ) -> list[GraphRelationship]:
        statement = select(GraphRelationship).where(
            GraphRelationship.source_node_id == source_node_id,
            GraphRelationship.target_node_id == target_node_id,
        )
        return list(self._session.scalars(statement).all())

    def get_by_type_between(
        self,
        *,
        source_node_id: UUID,
        target_node_id: UUID,
        relationship_type: str,
    ) -> GraphRelationship | None:
        return self._session.scalar(
            select(GraphRelationship).where(
                GraphRelationship.source_node_id == source_node_id,
                GraphRelationship.target_node_id == target_node_id,
                GraphRelationship.relationship_type == relationship_type,
            )
        )

    def list_relationships(
        self,
        *,
        organisation_id: UUID | None = None,
        source_node_id: UUID | None = None,
        target_node_id: UUID | None = None,
        relationship_type: str | None = None,
        relationship_status: str | None = None,
        verification_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphRelationship]:
        statement = select(GraphRelationship)
        conditions: list[Any] = []

        if organisation_id is not None:
            conditions.append(GraphRelationship.organisation_id == organisation_id)
        if source_node_id is not None:
            conditions.append(GraphRelationship.source_node_id == source_node_id)
        if target_node_id is not None:
            conditions.append(GraphRelationship.target_node_id == target_node_id)
        if relationship_type is not None:
            conditions.append(GraphRelationship.relationship_type == relationship_type)
        if relationship_status is not None:
            conditions.append(
                GraphRelationship.relationship_status == relationship_status
            )
        if verification_status is not None:
            conditions.append(
                GraphRelationship.verification_status == verification_status
            )

        # Only non-expired/non-retired relationships by default is handled at the
        # service layer; here we allow the caller to filter explicitly.
        if conditions:
            statement = statement.where(*conditions)

        statement = (
            statement.order_by(GraphRelationship.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def count_relationships(
        self,
        *,
        organisation_id: UUID | None = None,
        source_node_id: UUID | None = None,
        target_node_id: UUID | None = None,
        relationship_type: str | None = None,
        relationship_status: str | None = None,
        verification_status: str | None = None,
    ) -> int:
        statement = select(func.count()).select_from(GraphRelationship)
        conditions: list[Any] = []

        if organisation_id is not None:
            conditions.append(GraphRelationship.organisation_id == organisation_id)
        if source_node_id is not None:
            conditions.append(GraphRelationship.source_node_id == source_node_id)
        if target_node_id is not None:
            conditions.append(GraphRelationship.target_node_id == target_node_id)
        if relationship_type is not None:
            conditions.append(GraphRelationship.relationship_type == relationship_type)
        if relationship_status is not None:
            conditions.append(
                GraphRelationship.relationship_status == relationship_status
            )
        if verification_status is not None:
            conditions.append(
                GraphRelationship.verification_status == verification_status
            )

        if conditions:
            statement = statement.where(*conditions)
        return int(self._session.scalar(statement) or 0)

    def outgoing(
        self,
        *,
        node_id: UUID,
        organisation_id: UUID | None = None,
        relationship_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphRelationship]:
        statement = select(GraphRelationship).where(
            GraphRelationship.source_node_id == node_id
        )
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(GraphRelationship.organisation_id == organisation_id)
        if relationship_status is not None:
            conditions.append(
                GraphRelationship.relationship_status == relationship_status
            )
        if conditions:
            statement = statement.where(*conditions)
        statement = (
            statement.order_by(GraphRelationship.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def incoming(
        self,
        *,
        node_id: UUID,
        organisation_id: UUID | None = None,
        relationship_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphRelationship]:
        statement = select(GraphRelationship).where(
            GraphRelationship.target_node_id == node_id
        )
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(GraphRelationship.organisation_id == organisation_id)
        if relationship_status is not None:
            conditions.append(
                GraphRelationship.relationship_status == relationship_status
            )
        if conditions:
            statement = statement.where(*conditions)
        statement = (
            statement.order_by(GraphRelationship.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def add(self, relationship: GraphRelationship) -> GraphRelationship:
        self._session.add(relationship)
        self._session.flush()
        return relationship

    def delete(self, relationship: GraphRelationship) -> None:
        self._session.delete(relationship)
        self._session.flush()
