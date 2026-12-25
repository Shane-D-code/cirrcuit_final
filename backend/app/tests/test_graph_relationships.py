"""Batch 04: Graph relationship tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.modules.knowledge_graph.models.graph_relationship import GraphRelationship
from app.modules.knowledge_graph.services.compatibility_registry import (
    RelationshipCompatibilityRegistry,
)
from app.modules.knowledge_graph.services.graph_node_service import GraphNodeService
from app.modules.knowledge_graph.services.graph_relationship_service import (
    GraphRelationshipService,
)


def _make_node(session, *, entity_type, org_id, display_name="Node"):
    service = GraphNodeService(session)
    return service.register_node(
        entity_type=entity_type,
        entity_id=uuid.uuid4(),
        display_name=display_name,
        organisation_id=org_id,
    )


def test_compatibility_registry_permits_valid_combination():
    registry = RelationshipCompatibilityRegistry()
    assert (
        registry.is_permitted(
            source_type="FACILITY",
            relationship_type="OPERATES_PROCESS",
            target_type="INDUSTRIAL_PROCESS",
        )
        is True
    )


def test_compatibility_registry_rejects_invalid_combination():
    registry = RelationshipCompatibilityRegistry()
    assert (
        registry.is_permitted(
            source_type="MATERIAL_CONCEPT",
            relationship_type="OPERATES_PROCESS",
            target_type="INDUSTRIAL_PROCESS",
        )
        is False
    )


def test_create_relationship_valid(db_session, organisation_id):
    service = GraphRelationshipService(db_session)

    facility = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    rel = service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    assert rel.id is not None
    assert rel.relationship_status == "PROPOSED"
    assert rel.verification_status == "UNVERIFIED"


def test_create_relationship_rejects_invalid_combination(db_session, organisation_id):
    service = GraphRelationshipService(db_session)
    material = _make_node(
        db_session, entity_type="MATERIAL_CONCEPT", org_id=organisation_id
    )
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    try:
        service.create_relationship(
            source_node_id=material.id,
            target_node_id=process.id,
            relationship_type="OPERATES_PROCESS",
            organisation_id=organisation_id,
        )
        raise AssertionError("Expected ValidationError for invalid combination")
    except ValidationError:
        pass


def test_create_relationship_self_loop_rejected(db_session, organisation_id):
    service = GraphRelationshipService(db_session)
    node = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)

    try:
        service.create_relationship(
            source_node_id=node.id,
            target_node_id=node.id,
            relationship_type="PART_OF",
            organisation_id=organisation_id,
        )
        raise AssertionError("Expected ValidationError for self relationship")
    except ValidationError:
        pass


def test_duplicate_relationship_rejected(db_session, organisation_id):
    service = GraphRelationshipService(db_session)
    facility = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
    )
    try:
        service.create_relationship(
            source_node_id=facility.id,
            target_node_id=process.id,
            relationship_type="OPERATES_PROCESS",
            organisation_id=organisation_id,
        )
        raise AssertionError("Expected ConflictError for duplicate relationship")
    except ConflictError:
        pass


def test_relationship_verify_and_reject(db_session, organisation_id):
    service = GraphRelationshipService(db_session)
    facility = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    rel = service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    assert rel.relationship_status == "PROPOSED"

    verified = service.verify_relationship(
        relationship_id=rel.id,
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    assert verified.relationship_status == "VERIFIED"
    assert verified.verification_status == "VERIFIED"

    try:
        service.verify_relationship(
            relationship_id=rel.id,
            organisation_id=organisation_id,
            actor_user_id=None,
        )
        raise AssertionError("Expected ConflictError for re-verify")
    except ConflictError:
        pass

    rejected = service.reject_relationship(
        relationship_id=rel.id,
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    assert rejected.relationship_status == "REJECTED"


def test_relationship_evidence_required_types(db_session, organisation_id):
    service = GraphRelationshipService(db_session)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )
    waste = _make_node(db_session, entity_type="WASTE_STREAM", org_id=organisation_id)

    try:
        service.create_relationship(
            source_node_id=process.id,
            target_node_id=waste.id,
            relationship_type="GENERATES_WASTE",
            organisation_id=organisation_id,
            provenance_type="DOCUMENT_EXTRACTED",
        )
        raise AssertionError("Expected ValidationError for missing evidence")
    except ValidationError:
        pass

    rel = service.create_relationship(
        source_node_id=process.id,
        target_node_id=waste.id,
        relationship_type="GENERATES_WASTE",
        organisation_id=organisation_id,
        provenance_type="USER_DECLARED",
    )
    assert rel.relationship_status == "PROPOSED"


def test_get_relationship_and_list(db_session, organisation_id):
    service = GraphRelationshipService(db_session)
    facility = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
    )

    rels = service.list_relationships(organisation_id=organisation_id)
    assert len(rels) == 1
    assert service.count_relationships(organisation_id=organisation_id) == 1


def test_relationship_cross_org_update_rejected(db_session, organisation_id):
    other_org = uuid.uuid4()
    service = GraphRelationshipService(db_session)
    facility = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    rel = service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
    )
    try:
        service.update_relationship(
            relationship_id=rel.id,
            organisation_id=other_org,
            relationship_description="hacked",
            actor_user_id=None,
        )
        raise AssertionError("Expected NotFoundError for cross-org update")
    except NotFoundError:
        pass


def test_relationship_statuses(db_session, organisation_id):
    facility = _make_node(db_session, entity_type="FACILITY", org_id=organisation_id)
    process = _make_node(
        db_session, entity_type="INDUSTRIAL_PROCESS", org_id=organisation_id
    )

    for status in (
        "PROPOSED",
        "UNDER_REVIEW",
        "VERIFIED",
        "REJECTED",
        "EXPIRED",
        "RETIRED",
    ):
        rel = GraphRelationship(
            source_node_id=facility.id,
            target_node_id=process.id,
            relationship_type="OPERATES_PROCESS",
            relationship_status=status,
            organisation_id=organisation_id,
        )
        db_session.add(rel)
        db_session.flush()
        assert rel.relationship_status == status
        db_session.expunge(rel)
