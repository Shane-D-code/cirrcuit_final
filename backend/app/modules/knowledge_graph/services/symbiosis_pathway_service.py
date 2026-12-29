"""Batch 04: IndustrialSymbiosisPathway service.

Represents a structured sequence of industrial relationships from resource
generation to a potential receiving application.  Pathways are structural
hypotheses: a pathway must not be marked VERIFIED merely because its nodes
exist; each relationship and dependency must be independently evaluated.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.knowledge_graph.models.enums import (
    GraphNodeStatus,
    GraphNodeType,
    PathwayStatus,
)
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.models.symbiosis_pathway import (
    IndustrialSymbiosisPathway,
    PathwayStage,
)
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)
from app.modules.knowledge_graph.repositories.symbiosis_pathway_repository import (
    SymbiosisPathwayRepository,
)


class SymbiosisPathwayService:
    def __init__(
        self,
        session,
        pathway_repository: SymbiosisPathwayRepository | None = None,
        node_repository: GraphNodeRepository | None = None,
    ) -> None:
        self._session = session
        self._pathways = pathway_repository or SymbiosisPathwayRepository(session)
        self._nodes = node_repository or GraphNodeRepository(session)

    def create_pathway(
        self,
        *,
        organisation_id: UUID,
        pathway_name: str,
        starting_node_id: UUID,
        ending_node_id: UUID,
        description: str | None = None,
        pathway_status: str = PathwayStatus.PROPOSED,
        pathway_version: str = "1.0",
        evidence_references: str | None = None,
        stages: list[dict] | None = None,
        actor_user_id: UUID | None = None,
        register_graph_node: bool = True,
    ) -> IndustrialSymbiosisPathway:
        """Create a pathway with optional ordered stages."""
        start_node = self._nodes.get_by_id(starting_node_id)
        if start_node is None:
            raise NotFoundError(
                "starting_node_not_found", "Starting graph node not found."
            )
        end_node = self._nodes.get_by_id(ending_node_id)
        if end_node is None:
            raise NotFoundError("ending_node_not_found", "Ending graph node not found.")

        pathway = IndustrialSymbiosisPathway(
            pathway_name=pathway_name,
            description=description,
            starting_node_id=starting_node_id,
            ending_node_id=ending_node_id,
            pathway_status=pathway_status,
            pathway_version=pathway_version,
            organisation_id=organisation_id,
            evidence_references=evidence_references,
        )
        self._pathways.add(pathway)
        self._session.flush()

        if register_graph_node:
            existing_node = self._nodes.get_by_entity(
                entity_type=GraphNodeType.PATHWAY, entity_id=pathway.id
            )
            if existing_node is None:
                self._nodes.add(
                    GraphNode(
                        entity_type=GraphNodeType.PATHWAY,
                        entity_id=pathway.id,
                        organisation_id=organisation_id,
                        display_name=pathway_name,
                        canonical_identifier=pathway_name,
                        node_status=GraphNodeStatus.ACTIVE,
                        source_type="USER_ENTERED",
                        description=description,
                    )
                )
                self._session.flush()

        if stages:
            for index, stage_data in enumerate(stages):
                self.add_stage(
                    pathway_id=pathway.id,
                    organisation_id=organisation_id,
                    stage_order=stage_data.get("stage_order", index + 1),
                    stage_type=stage_data.get("stage_type", "PROCESSING"),
                    node_id=stage_data.get("node_id"),
                    relationship_id=stage_data.get("relationship_id"),
                    description=stage_data.get("description"),
                    evidence_reference=stage_data.get("evidence_reference"),
                    status=stage_data.get("status", "PROPOSED"),
                )

        self._session.commit()
        return pathway

    def get_pathway(
        self, pathway_id: UUID, organisation_id: UUID
    ) -> IndustrialSymbiosisPathway:
        pathway = self._pathways.get_by_id(pathway_id)
        if pathway is None:
            raise NotFoundError(
                "pathway_not_found", "Industrial symbiosis pathway not found."
            )
        if pathway.organisation_id != organisation_id:
            raise NotFoundError(
                "pathway_not_found", "Industrial symbiosis pathway not found."
            )
        return pathway

    def list_pathways(
        self, *, organisation_id: UUID, **kwargs
    ) -> list[IndustrialSymbiosisPathway]:
        return self._pathways.list_pathways(organisation_id=organisation_id, **kwargs)

    def count_pathways(self, *, organisation_id: UUID, **kwargs) -> int:
        return self._pathways.count_pathways(organisation_id=organisation_id, **kwargs)

    def add_stage(
        self,
        *,
        pathway_id: UUID,
        organisation_id: UUID,
        stage_order: int,
        stage_type: str,
        node_id: UUID | None = None,
        relationship_id: UUID | None = None,
        description: str | None = None,
        evidence_reference: str | None = None,
        status: str = "PROPOSED",
    ) -> PathwayStage:
        self.get_pathway(pathway_id, organisation_id)
        stage = PathwayStage(
            pathway_id=pathway_id,
            stage_order=stage_order,
            stage_type=stage_type,
            node_id=node_id,
            relationship_id=relationship_id,
            description=description,
            evidence_reference=evidence_reference,
            status=status,
        )
        self._pathways.add_stage(stage)
        self._session.commit()
        return stage

    def update_pathway(
        self,
        *,
        pathway_id: UUID,
        organisation_id: UUID,
        pathway_name: str | None = None,
        description: str | None = None,
        pathway_status: str | None = None,
        pathway_version: str | None = None,
        evidence_references: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> IndustrialSymbiosisPathway:
        pathway = self.get_pathway(pathway_id, organisation_id)

        changed_fields: list[str] = []
        fields = {
            "pathway_name": pathway_name,
            "description": description,
            "pathway_status": pathway_status,
            "pathway_version": pathway_version,
            "evidence_references": evidence_references,
        }
        for field, value in fields.items():
            if value is not None:
                setattr(pathway, field, value)
                changed_fields.append(field)

        if changed_fields:
            pathway.updated_at = datetime.now(UTC)
            self._session.commit()

        return pathway

    def review_pathway(
        self,
        *,
        pathway_id: UUID,
        organisation_id: UUID,
        pathway_status: str,
        reviewed_by_user_id: UUID | None = None,
        review_notes: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> IndustrialSymbiosisPathway:
        """Review a pathway: ADMIN/ANALYST set PROPOSED -> UNDER_REVIEW, etc.

        A pathway must not be marked VERIFIED merely because its nodes exist.
        """
        pathway = self.get_pathway(pathway_id, organisation_id)

        if pathway_status not in (
            PathwayStatus.PROPOSED,
            PathwayStatus.UNDER_REVIEW,
            PathwayStatus.PARTIALLY_VERIFIED,
            PathwayStatus.VERIFIED,
            PathwayStatus.REJECTED,
            PathwayStatus.RETIRED,
        ):
            raise ValidationError("invalid_pathway_status", "Invalid pathway status.")

        # Prevent auto-verification: VERIFIED requires explicit review.
        pathway.pathway_status = pathway_status
        pathway.reviewed_by_user_id = reviewed_by_user_id
        pathway.reviewed_at = datetime.now(UTC)
        if review_notes is not None:
            pathway.review_notes = review_notes
        pathway.updated_at = datetime.now(UTC)
        self._session.commit()
        return pathway

    def delete_pathway(self, *, pathway_id: UUID, organisation_id: UUID) -> None:
        pathway = self.get_pathway(pathway_id, organisation_id)
        self._pathways.delete(pathway)
        self._session.commit()


__all__ = ["SymbiosisPathwayService"]
