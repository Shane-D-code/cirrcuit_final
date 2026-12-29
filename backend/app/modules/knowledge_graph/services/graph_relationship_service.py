"""Batch 04: GraphRelationship service.

Creates, retrieves, verifies and rejects typed graph relationships.  Every
create is validated against the relationship compatibility registry, the
organisation boundary, duplicate constraints and provenance rules before
persistence.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.modules.knowledge_graph.models.enums import GraphRelationshipStatus
from app.modules.knowledge_graph.models.graph_relationship import GraphRelationship
from app.modules.knowledge_graph.models.graph_relationship_evidence import (
    GraphRelationshipEvidence,
)
from app.modules.knowledge_graph.models.graph_review_event import GraphReviewEvent
from app.modules.knowledge_graph.repositories.graph_node_repository import (
    GraphNodeRepository,
)
from app.modules.knowledge_graph.repositories.graph_relationship_repository import (
    GraphRelationshipRepository,
)
from app.modules.knowledge_graph.services.compatibility_registry import (
    EVIDENCE_REQUIRED_RELATIONSHIP_TYPES,
    RelationshipCompatibilityRegistry,
)

if TYPE_CHECKING:  # pragma: no cover - type checking only
    from app.modules.knowledge_graph.models.graph_node import GraphNode


class GraphRelationshipService:
    def __init__(
        self,
        session,
        relationship_repository: GraphRelationshipRepository | None = None,
        node_repository: GraphNodeRepository | None = None,
        compatibility_registry: RelationshipCompatibilityRegistry | None = None,
    ) -> None:
        self._session = session
        self._relationships = relationship_repository or GraphRelationshipRepository(
            session
        )
        self._nodes = node_repository or GraphNodeRepository(session)
        self._compatibility = (
            compatibility_registry or RelationshipCompatibilityRegistry()
        )

    def create_relationship(
        self,
        *,
        source_node_id: UUID,
        target_node_id: UUID,
        relationship_type: str,
        relationship_description: str | None = None,
        organisation_id: UUID,
        source_reference: str | None = None,
        evidence_record_id: UUID | None = None,
        provenance_type: str | None = None,
        verification_status: str = "UNVERIFIED",
        confidence_metadata: dict | None = None,
        valid_from: datetime | None = None,
        valid_until: datetime | None = None,
        contributed_by_user_id: UUID | None = None,
        actor_user_id: UUID | None = None,
        auto_verify: bool = False,
    ) -> GraphRelationship:
        """Create a validated graph relationship.

        Validation order:
          1. Source and target nodes exist.
          2. Relationship type is permitted between those entity types.
          3. Organisation access (source/target must be visible to the org).
          4. No duplicate relationship of the same type between the nodes.
          5. Provenance: evidence-required types need evidence or review.
        """
        source_node = self._nodes.get_by_id(source_node_id)
        if source_node is None:
            raise NotFoundError("source_node_not_found", "Source graph node not found.")
        target_node = self._nodes.get_by_id(target_node_id)
        if target_node is None:
            raise NotFoundError("target_node_not_found", "Target graph node not found.")

        if source_node_id == target_node_id:
            raise ValidationError(
                "self_relationship_not_permitted",
                "A node cannot have a relationship to itself.",
            )

        self._enforce_node_access(source_node, organisation_id)
        self._enforce_node_access(target_node, organisation_id)

        if not self._compatibility.is_permitted(
            source_type=source_node.entity_type,
            relationship_type=relationship_type,
            target_type=target_node.entity_type,
        ):
            permitted = self._compatibility.get_permitted_targets(
                source_type=source_node.entity_type,
                relationship_type=relationship_type,
            )
            raise ValidationError(
                "relationship_type_not_permitted",
                f"Relationship '{relationship_type}' is not permitted from "
                f"'{source_node.entity_type}' to '{target_node.entity_type}'.",
                details={"permitted_targets": sorted(permitted)},
            )

        duplicate = self._relationships.get_by_type_between(
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            relationship_type=relationship_type,
        )
        if duplicate is not None:
            raise ConflictError(
                "duplicate_relationship",
                "A relationship of this type already exists between these nodes.",
                details={
                    "relationship_id": str(duplicate.id),
                    "status": duplicate.relationship_status,
                },
            )

        # Provenance rule: evidence-required relationship types must carry an
        # evidence record or an explicit human review provenance.
        if (
            relationship_type in EVIDENCE_REQUIRED_RELATIONSHIP_TYPES
            and evidence_record_id is None
            and provenance_type
            not in (
                "USER_DECLARED",
                "TECHNICAL_REVIEWED",
                "EXTERNALLY_VERIFIED",
            )
        ):
            raise ValidationError(
                "evidence_required",
                f"Relationship type '{relationship_type}' requires supporting "
                "evidence or an approved human review.",
            )

        if auto_verify:
            relationship_status = GraphRelationshipStatus.VERIFIED
            verification_status = "VERIFIED"
        else:
            relationship_status = GraphRelationshipStatus.PROPOSED
            if verification_status in ("VERIFIED", "EXTERNALLY_VERIFIED"):
                verification_status = "PENDING"

        relationship = GraphRelationship(
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            relationship_type=relationship_type,
            relationship_description=relationship_description,
            relationship_status=relationship_status,
            organisation_id=organisation_id,
            source_reference=source_reference,
            evidence_reference=evidence_record_id,
            verification_status=verification_status,
            confidence_metadata=confidence_metadata or {},
            valid_from=valid_from,
            valid_until=valid_until,
        )
        self._relationships.add(relationship)
        self._session.flush()

        if evidence_record_id is not None:
            self._link_evidence(
                graph_relationship_id=relationship.id,
                evidence_record_id=evidence_record_id,
                organisation_id=organisation_id,
                contributed_by_user_id=contributed_by_user_id or actor_user_id,
                provenance_type=provenance_type or "UNKNOWN",
            )

        self._record_review_event(
            action="CREATED",
            entity_type="graph_relationship",
            entity_id=relationship.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
            metadata={
                "source_node_id": str(source_node_id),
                "target_node_id": str(target_node_id),
                "relationship_type": relationship_type,
                "status": relationship_status,
            },
        )
        return relationship

    def get_relationship(
        self, relationship_id: UUID, organisation_id: UUID | None = None
    ) -> GraphRelationship:
        relationship = self._relationships.get_by_id(relationship_id)
        if relationship is None:
            raise NotFoundError(
                "graph_relationship_not_found", "Graph relationship not found."
            )
        # Organisation-scoped relationships are visible only to their owning org.
        if (
            relationship.organisation_id is not None
            and organisation_id is not None
            and relationship.organisation_id != organisation_id
        ):
            raise NotFoundError(
                "graph_relationship_not_found", "Graph relationship not found."
            )
        return relationship

    def list_relationships(self, **kwargs) -> list[GraphRelationship]:
        return self._relationships.list_relationships(**kwargs)

    def count_relationships(self, **kwargs) -> int:
        return self._relationships.count_relationships(**kwargs)

    def outgoing(
        self, *, node_id: UUID, organisation_id: UUID, **kwargs
    ) -> list[GraphRelationship]:
        relationship = None  # placeholder to keep mypy happy (unused)
        del relationship
        return self._relationships.outgoing(
            node_id=node_id, organisation_id=organisation_id, **kwargs
        )

    def incoming(
        self, *, node_id: UUID, organisation_id: UUID, **kwargs
    ) -> list[GraphRelationship]:
        return self._relationships.incoming(
            node_id=node_id, organisation_id=organisation_id, **kwargs
        )

    def update_relationship(
        self,
        *,
        relationship_id: UUID,
        organisation_id: UUID,
        relationship_description: str | None = None,
        relationship_status: str | None = None,
        verification_status: str | None = None,
        confidence_metadata: dict | None = None,
        valid_from: datetime | None = None,
        valid_until: datetime | None = None,
        actor_user_id: UUID | None = None,
    ) -> GraphRelationship:
        relationship = self.get_relationship(relationship_id)
        self._enforce_relationship_org(relationship, organisation_id)

        changed_fields: list[str] = []
        if relationship_description is not None:
            relationship.relationship_description = relationship_description
            changed_fields.append("relationship_description")
        if relationship_status is not None:
            relationship.relationship_status = relationship_status
            changed_fields.append("relationship_status")
        if verification_status is not None:
            relationship.verification_status = verification_status
            changed_fields.append("verification_status")
        if confidence_metadata is not None:
            relationship.confidence_metadata = confidence_metadata
            changed_fields.append("confidence_metadata")
        if valid_from is not None:
            relationship.valid_from = valid_from
            changed_fields.append("valid_from")
        if valid_until is not None:
            relationship.valid_until = valid_until
            changed_fields.append("valid_until")

        if changed_fields:
            relationship.updated_at = datetime.now(UTC)
            self._session.flush()
            self._record_review_event(
                action="UPDATED",
                entity_type="graph_relationship",
                entity_id=relationship.id,
                organisation_id=organisation_id,
                actor_user_id=actor_user_id,
                metadata={"fields": changed_fields},
            )
        return relationship

    def verify_relationship(
        self,
        *,
        relationship_id: UUID,
        organisation_id: UUID,
        actor_user_id: UUID | None = None,
        evidence_record_id: UUID | None = None,
        provenance_type: str | None = "TECHNICAL_REVIEWED",
    ) -> GraphRelationship:
        relationship = self.get_relationship(relationship_id)
        self._enforce_relationship_org(relationship, organisation_id)

        if relationship.relationship_status == GraphRelationshipStatus.VERIFIED:
            raise ConflictError(
                "already_verified",
                "Relationship is already verified.",
            )

        relationship.relationship_status = GraphRelationshipStatus.VERIFIED
        relationship.verification_status = "VERIFIED"
        relationship.updated_at = datetime.now(UTC)
        self._session.flush()

        if evidence_record_id is not None:
            relationship.evidence_reference = evidence_record_id
            self._link_evidence(
                graph_relationship_id=relationship.id,
                evidence_record_id=evidence_record_id,
                organisation_id=organisation_id,
                contributed_by_user_id=actor_user_id,
                provenance_type=provenance_type or "TECHNICAL_REVIEWED",
            )

        self._record_review_event(
            action="VERIFIED",
            entity_type="graph_relationship",
            entity_id=relationship.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
        )
        return relationship

    def reject_relationship(
        self,
        *,
        relationship_id: UUID,
        organisation_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> GraphRelationship:
        relationship = self.get_relationship(relationship_id)
        self._enforce_relationship_org(relationship, organisation_id)

        if relationship.relationship_status == GraphRelationshipStatus.REJECTED:
            raise ConflictError(
                "already_rejected",
                "Relationship is already rejected.",
            )

        relationship.relationship_status = GraphRelationshipStatus.REJECTED
        relationship.verification_status = "REJECTED"
        relationship.updated_at = datetime.now(UTC)
        self._session.flush()

        self._record_review_event(
            action="REJECTED",
            entity_type="graph_relationship",
            entity_id=relationship.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
        )
        return relationship

    def retire_relationship(
        self,
        *,
        relationship_id: UUID,
        organisation_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> GraphRelationship:
        relationship = self.get_relationship(relationship_id)
        self._enforce_relationship_org(relationship, organisation_id)

        relationship.relationship_status = GraphRelationshipStatus.RETIRED
        relationship.updated_at = datetime.now(UTC)
        self._session.flush()

        self._record_review_event(
            action="RETIRED",
            entity_type="graph_relationship",
            entity_id=relationship.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
        )
        return relationship

    def link_evidence(
        self,
        *,
        relationship_id: UUID,
        organisation_id: UUID,
        evidence_record_id: UUID,
        contributed_by_user_id: UUID | None = None,
        provenance_type: str = "UNKNOWN",
        source_document: str | None = None,
        source_observation: str | None = None,
        source_facility_record: str | None = None,
        source_process_record: str | None = None,
        extracted_text: str | None = None,
        page_or_table_location: str | None = None,
        verification_state: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> GraphRelationshipEvidence:
        relationship = self.get_relationship(relationship_id)
        self._enforce_relationship_org(relationship, organisation_id)

        evidence = GraphRelationshipEvidence(
            graph_relationship_id=relationship.id,
            evidence_record_id=evidence_record_id,
            organisation_id=organisation_id,
            contributed_by_user_id=contributed_by_user_id or actor_user_id,
            provenance_type=provenance_type,
            source_document=source_document,
            source_observation=source_observation,
            source_facility_record=source_facility_record,
            source_process_record=source_process_record,
            extracted_text=extracted_text,
            page_or_table_location=page_or_table_location,
            verification_state=verification_state,
        )
        self._session.add(evidence)
        self._session.flush()

        self._record_review_event(
            action="UPDATED",
            entity_type="graph_relationship",
            entity_id=relationship.id,
            organisation_id=organisation_id,
            actor_user_id=actor_user_id,
            metadata={"evidence_linked": str(evidence_record_id)},
        )
        return evidence

    # ------------------------------------------------------------------
    # Access control helpers
    # ------------------------------------------------------------------
    def _enforce_node_access(self, node: GraphNode, organisation_id: UUID) -> None:
        if node.organisation_id is not None and node.organisation_id != organisation_id:
            raise NotFoundError("graph_node_not_found", "Graph node not found.")

    def _enforce_relationship_org(
        self, relationship: GraphRelationship, organisation_id: UUID
    ) -> None:
        if relationship.organisation_id != organisation_id:
            raise NotFoundError(
                "graph_relationship_not_found", "Graph relationship not found."
            )

    def _link_evidence(
        self,
        *,
        graph_relationship_id: UUID,
        evidence_record_id: UUID,
        organisation_id: UUID,
        contributed_by_user_id: UUID | None,
        provenance_type: str,
    ) -> None:
        evidence = GraphRelationshipEvidence(
            graph_relationship_id=graph_relationship_id,
            evidence_record_id=evidence_record_id,
            organisation_id=organisation_id,
            contributed_by_user_id=contributed_by_user_id,
            provenance_type=provenance_type,
        )
        self._session.add(evidence)
        self._session.flush()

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


__all__ = ["GraphRelationshipService"]
