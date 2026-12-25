"""Batch 04: Relationship compatibility registry.

Defines which (source_node_type, relationship_type, target_node_type)
combinations are semantically permitted in the industrial knowledge graph.
Semantically invalid combinations are rejected before persistence.

The registry is data-driven so new combinations can be added without code
changes, but the initial set reflects the industrial domain model described
in Batch 04 Module B.
"""

from __future__ import annotations

from collections.abc import Iterable

from app.modules.knowledge_graph.models.enums import GraphNodeType

# Relationship types that require explicit supporting evidence or an approved
# human review before they can leave PROPOSED / UNDER_REVIEW.
EVIDENCE_REQUIRED_RELATIONSHIP_TYPES: frozenset[str] = frozenset(
    {
        "GENERATES_BYPRODUCT",
        "GENERATES_WASTE",
        "POTENTIALLY_USED_IN",
        "MEETS_CHECKED_REQUIREMENTS_FOR",
        "ACTUAL_RESOURCE_TRANSFER",
        "VERIFIED_BY",
    }
)


# Allowed combinations: (source_type, relationship_type) -> set of target types.
_COMPATIBLE_TARGETS: dict[tuple[str, str], frozenset[str]] = {
    # ── Organisation and facility ──────────────────────────────────────
    (GraphNodeType.ORGANISATION, "OWNS"): {
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.ORGANISATION, "OPERATES"): {
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.ORGANISATION, "MANAGES"): {
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.FACILITY, "PART_OF"): {
        GraphNodeType.ORGANISATION,
    },
    (GraphNodeType.FACILITY, "LOCATED_AT"): {
        GraphNodeType.INDUSTRIAL_SECTOR,
    },
    # ── Industrial processes ───────────────────────────────────────────
    (GraphNodeType.FACILITY, "OPERATES_PROCESS"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "USES_INPUT"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.MATERIAL_CONCEPT,
        GraphNodeType.MATERIAL_PROFILE,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "GENERATES_OUTPUT"): {
        GraphNodeType.FINISHED_PRODUCT,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.MATERIAL_PROFILE,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "GENERATES_BYPRODUCT"): {
        GraphNodeType.BYPRODUCT,
        GraphNodeType.RECOVERED_RESOURCE,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "GENERATES_WASTE"): {
        GraphNodeType.WASTE_STREAM,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "TREATS"): {
        GraphNodeType.WASTE_STREAM,
        GraphNodeType.BYPRODUCT,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "PROCESSES"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.MATERIAL_PROFILE,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "TRANSFORMS"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.FINISHED_PRODUCT,
        GraphNodeType.BYPRODUCT,
        GraphNodeType.WASTE_STREAM,
        GraphNodeType.RECOVERED_RESOURCE,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "RECOVERS"): {
        GraphNodeType.RECOVERED_RESOURCE,
        GraphNodeType.BYPRODUCT,
    },
    # ── Material relationships ─────────────────────────────────────────
    (GraphNodeType.RAW_MATERIAL, "DERIVED_FROM"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.MATERIAL_CONCEPT,
    },
    (GraphNodeType.INTERMEDIATE_MATERIAL, "DERIVED_FROM"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.WASTE_STREAM,
        GraphNodeType.BYPRODUCT,
    },
    (GraphNodeType.FINISHED_PRODUCT, "DERIVED_FROM"): {
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.RAW_MATERIAL,
    },
    (GraphNodeType.WASTE_STREAM, "RECOVERED_FROM"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.BYPRODUCT, "RECOVERED_FROM"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.RECOVERED_RESOURCE, "RECOVERED_FROM"): {
        GraphNodeType.WASTE_STREAM,
        GraphNodeType.BYPRODUCT,
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.MATERIAL_CONCEPT, "CLASSIFIED_AS"): {
        GraphNodeType.MATERIAL_CATEGORY,
    },
    (GraphNodeType.RAW_MATERIAL, "CONTAINS"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
    },
    (GraphNodeType.MATERIAL_PROFILE, "CONTAINS"): {
        GraphNodeType.MATERIAL_CONCEPT,
    },
    # ── Application relationships ──────────────────────────────────────
    (GraphNodeType.RAW_MATERIAL, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.INTERMEDIATE_MATERIAL, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.FINISHED_PRODUCT, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.BYPRODUCT, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.RECOVERED_RESOURCE, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.WASTE_STREAM, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_PROFILE, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_CONCEPT, "POTENTIALLY_USED_IN"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.RAW_MATERIAL, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.INTERMEDIATE_MATERIAL, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.FINISHED_PRODUCT, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.BYPRODUCT, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.RECOVERED_RESOURCE, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.WASTE_STREAM, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_PROFILE, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_CONCEPT, "EVALUATED_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_PROFILE, "MEETS_CHECKED_REQUIREMENTS_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_PROFILE, "DOES_NOT_MEET_CHECKED_REQUIREMENTS_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    (GraphNodeType.MATERIAL_PROFILE, "REQUIRES_FURTHER_TESTING_FOR"): {
        GraphNodeType.INDUSTRIAL_APPLICATION,
    },
    # ── Evidence relationships ─────────────────────────────────────────
    (GraphNodeType.MATERIAL_PROPERTY_OBSERVATION, "SUPPORTED_BY"): {
        GraphNodeType.EVIDENCE_RECORD,
    },
    (GraphNodeType.MATERIAL_PROFILE, "VERIFIED_BY"): {
        GraphNodeType.EVIDENCE_RECORD,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "VERIFIED_BY"): {
        GraphNodeType.EVIDENCE_RECORD,
    },
    (GraphNodeType.FACILITY, "VERIFIED_BY"): {
        GraphNodeType.EVIDENCE_RECORD,
    },
    (GraphNodeType.MATERIAL_PROPERTY_OBSERVATION, "ASSESSED_USING"): {
        GraphNodeType.EVIDENCE_RECORD,
    },
    # ── Resource exchange ──────────────────────────────────────────────
    (GraphNodeType.RAW_MATERIAL, "POTENTIAL_RESOURCE_SOURCE_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.INDUSTRIAL_APPLICATION,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.INTERMEDIATE_MATERIAL, "POTENTIAL_RESOURCE_SOURCE_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.INDUSTRIAL_APPLICATION,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.BYPRODUCT, "POTENTIAL_RESOURCE_SOURCE_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.INDUSTRIAL_APPLICATION,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.RECOVERED_RESOURCE, "POTENTIAL_RESOURCE_SOURCE_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.INDUSTRIAL_APPLICATION,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.WASTE_STREAM, "POTENTIAL_RESOURCE_SOURCE_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
        GraphNodeType.INDUSTRIAL_APPLICATION,
        GraphNodeType.FACILITY,
    },
    (GraphNodeType.INDUSTRIAL_PROCESS, "POTENTIAL_RESOURCE_RECEIVER_FOR"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.WASTE_STREAM,
        GraphNodeType.BYPRODUCT,
    },
    (GraphNodeType.FACILITY, "POTENTIAL_RESOURCE_RECEIVER_FOR"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.WASTE_STREAM,
        GraphNodeType.BYPRODUCT,
    },
    (GraphNodeType.INDUSTRIAL_APPLICATION, "POTENTIAL_RESOURCE_RECEIVER_FOR"): {
        GraphNodeType.RAW_MATERIAL,
        GraphNodeType.INTERMEDIATE_MATERIAL,
        GraphNodeType.BYPRODUCT,
        GraphNodeType.RECOVERED_RESOURCE,
    },
    (GraphNodeType.MATERIAL_PROFILE, "TRANSFERRED_TO"): {
        GraphNodeType.FACILITY,
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.BYPRODUCT, "TRANSFERRED_TO"): {
        GraphNodeType.FACILITY,
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.RECOVERED_RESOURCE, "TRANSFERRED_TO"): {
        GraphNodeType.FACILITY,
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.RAW_MATERIAL, "TRANSFORMED_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.INTERMEDIATE_MATERIAL, "TRANSFORMED_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
    (GraphNodeType.WASTE_STREAM, "TRANSFORMED_FOR"): {
        GraphNodeType.INDUSTRIAL_PROCESS,
    },
}


class RelationshipCompatibilityRegistry:
    """Validates whether a relationship type is permitted between two node types."""

    def __init__(self) -> None:
        self._compatible_targets = _COMPATIBLE_TARGETS

    def is_permitted(
        self, *, source_type: str, relationship_type: str, target_type: str
    ) -> bool:
        allowed = self._compatible_targets.get((source_type, relationship_type))
        if allowed is None:
            return False
        return target_type in allowed

    def get_permitted_targets(
        self, *, source_type: str, relationship_type: str
    ) -> frozenset[str]:
        return self._compatible_targets.get(
            (source_type, relationship_type), frozenset()
        )

    def get_registered_relationship_types(self) -> Iterable[str]:
        return {rel_type for (_src, rel_type) in self._compatible_targets}

    def is_evidence_required(self, *, relationship_type: str) -> bool:
        return relationship_type in EVIDENCE_REQUIRED_RELATIONSHIP_TYPES


__all__ = [
    "EVIDENCE_REQUIRED_RELATIONSHIP_TYPES",
    "RelationshipCompatibilityRegistry",
]
