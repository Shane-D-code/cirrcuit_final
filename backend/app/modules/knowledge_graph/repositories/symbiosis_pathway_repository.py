"""Batch 04: IndustrialSymbiosisPathway repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.knowledge_graph.models.symbiosis_pathway import (
    IndustrialSymbiosisPathway,
    PathwayStage,
)


class SymbiosisPathwayRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, pathway_id: UUID) -> IndustrialSymbiosisPathway | None:
        return self._session.get(IndustrialSymbiosisPathway, pathway_id)

    def list_pathways(
        self,
        *,
        organisation_id: UUID | None = None,
        pathway_status: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[IndustrialSymbiosisPathway]:
        statement = select(IndustrialSymbiosisPathway)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(
                IndustrialSymbiosisPathway.organisation_id == organisation_id
            )
        if pathway_status is not None:
            conditions.append(
                IndustrialSymbiosisPathway.pathway_status == pathway_status
            )
        if search:
            like = f"%{search}%"
            conditions.append(IndustrialSymbiosisPathway.pathway_name.ilike(like))
        if conditions:
            statement = statement.where(*conditions)
        statement = (
            statement.order_by(IndustrialSymbiosisPathway.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(statement).all())

    def count_pathways(
        self,
        *,
        organisation_id: UUID | None = None,
        pathway_status: str | None = None,
        search: str | None = None,
    ) -> int:
        statement = select(func.count()).select_from(IndustrialSymbiosisPathway)
        conditions: list[Any] = []
        if organisation_id is not None:
            conditions.append(
                IndustrialSymbiosisPathway.organisation_id == organisation_id
            )
        if pathway_status is not None:
            conditions.append(
                IndustrialSymbiosisPathway.pathway_status == pathway_status
            )
        if search:
            like = f"%{search}%"
            conditions.append(IndustrialSymbiosisPathway.pathway_name.ilike(like))
        if conditions:
            statement = statement.where(*conditions)
        return int(self._session.scalar(statement) or 0)

    def get_stages(self, pathway_id: UUID) -> list[PathwayStage]:
        statement = (
            select(PathwayStage)
            .where(PathwayStage.pathway_id == pathway_id)
            .order_by(PathwayStage.stage_order)
        )
        return list(self._session.scalars(statement).all())

    def add(self, pathway: IndustrialSymbiosisPathway) -> IndustrialSymbiosisPathway:
        self._session.add(pathway)
        self._session.flush()
        return pathway

    def add_stage(self, stage: PathwayStage) -> PathwayStage:
        self._session.add(stage)
        self._session.flush()
        return stage

    def delete(self, pathway: IndustrialSymbiosisPathway) -> None:
        self._session.delete(pathway)
        self._session.flush()
