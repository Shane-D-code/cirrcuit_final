"""Batch 04: Graph traversal tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import NotFoundError
from app.modules.knowledge_graph.models.enums import GraphNodeType
from app.modules.knowledge_graph.services.graph_node_service import GraphNodeService
from app.modules.knowledge_graph.services.graph_relationship_service import (
    GraphRelationshipService,
)
from app.modules.knowledge_graph.services.graph_traversal_service import (
    MAX_TRAVERSAL_DEPTH,
    GraphTraversalService,
)


def _node(session, *, entity_type, org_id, name):
    service = GraphNodeService(session)
    return service.register_node(
        entity_type=entity_type,
        entity_id=uuid.uuid4(),
        display_name=name,
        organisation_id=org_id,
    )


def test_one_hop_traversal(db_session, organisation_id):
    rel_service = GraphRelationshipService(session=db_session)
    facility = _node(
        db_session,
        entity_type=GraphNodeType.FACILITY,
        org_id=organisation_id,
        name="Plant",
    )
    process = _node(
        db_session,
        entity_type=GraphNodeType.INDUSTRIAL_PROCESS,
        org_id=organisation_id,
        name="Kiln",
    )

    rel_service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
        actor_user_id=None,
    )

    traversal = GraphTraversalService(db_session)
    result = traversal.traverse(
        start_node_id=facility.id,
        organisation_id=organisation_id,
        direction="outgoing",
        max_depth=1,
    )
    assert result.starting_node.node_id == facility.id
    assert len(result.nodes) == 1
    assert result.nodes[0].node_id == process.id
    assert len(result.edges) == 1
    assert result.edges[0].relationship_type == "OPERATES_PROCESS"


def test_traversal_depth_limit(db_session, organisation_id):
    rel_service = GraphRelationshipService(session=db_session)

    facility = _node(
        db_session,
        entity_type=GraphNodeType.FACILITY,
        org_id=organisation_id,
        name="N0",
    )
    process = _node(
        db_session,
        entity_type=GraphNodeType.INDUSTRIAL_PROCESS,
        org_id=organisation_id,
        name="N1",
    )
    material = _node(
        db_session,
        entity_type=GraphNodeType.RAW_MATERIAL,
        org_id=organisation_id,
        name="N2",
    )
    application = _node(
        db_session,
        entity_type=GraphNodeType.INDUSTRIAL_APPLICATION,
        org_id=organisation_id,
        name="N3",
    )
    rel_service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    rel_service.create_relationship(
        source_node_id=process.id,
        target_node_id=material.id,
        relationship_type="PROCESSES",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    rel_service.create_relationship(
        source_node_id=material.id,
        target_node_id=application.id,
        relationship_type="EVALUATED_FOR",
        organisation_id=organisation_id,
        actor_user_id=None,
    )

    traversal = GraphTraversalService(db_session)
    result = traversal.traverse(
        start_node_id=facility.id,
        organisation_id=organisation_id,
        direction="outgoing",
        max_depth=2,
    )
    reached = {n.node_id for n in result.nodes}
    assert process.id in reached
    assert material.id in reached
    assert application.id not in reached


def test_traversal_cycle_prevention(db_session, organisation_id):
    rel_service = GraphRelationshipService(session=db_session)

    a = _node(
        db_session,
        entity_type=GraphNodeType.RAW_MATERIAL,
        org_id=organisation_id,
        name="A",
    )
    b = _node(
        db_session,
        entity_type=GraphNodeType.RAW_MATERIAL,
        org_id=organisation_id,
        name="B",
    )

    rel_service.create_relationship(
        source_node_id=a.id,
        target_node_id=b.id,
        relationship_type="DERIVED_FROM",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    rel_service.create_relationship(
        source_node_id=b.id,
        target_node_id=a.id,
        relationship_type="DERIVED_FROM",
        organisation_id=organisation_id,
        actor_user_id=None,
    )

    traversal = GraphTraversalService(db_session)
    result = traversal.traverse(
        start_node_id=a.id,
        organisation_id=organisation_id,
        direction="outgoing",
        max_depth=MAX_TRAVERSAL_DEPTH,
    )
    reached = {n.node_id for n in result.nodes}
    assert b.id in reached
    edge_ids = [e.relationship_id for e in result.edges]
    assert len(edge_ids) == len(set(edge_ids))


def test_traversal_cross_org_rejected(db_session, organisation_id):
    other_org = uuid.uuid4()
    node_service = GraphNodeService(session=db_session)

    facility_a = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Plant A",
        organisation_id=organisation_id,
    )

    traversal = GraphTraversalService(db_session)
    try:
        traversal.traverse(
            start_node_id=facility_a.id,
            organisation_id=other_org,
            direction="outgoing",
            max_depth=2,
        )
        raise AssertionError("Expected NotFoundError for cross-org start node")
    except NotFoundError:
        pass


def test_global_node_accessible_in_traversal(db_session, organisation_id):
    rel_service = GraphRelationshipService(session=db_session)
    node_service = GraphNodeService(session=db_session)

    process = _node(
        db_session,
        entity_type=GraphNodeType.INDUSTRIAL_PROCESS,
        org_id=organisation_id,
        name="Kiln",
    )
    global_mat = node_service.register_node(
        entity_type=GraphNodeType.MATERIAL_CONCEPT,
        entity_id=uuid.uuid4(),
        display_name="Global Fly Ash",
        organisation_id=None,
        source_type="GLOBAL_REFERENCE",
    )

    rel_service.create_relationship(
        source_node_id=process.id,
        target_node_id=global_mat.id,
        relationship_type="USES_INPUT",
        organisation_id=organisation_id,
        actor_user_id=None,
    )

    traversal = GraphTraversalService(db_session)
    result = traversal.traverse(
        start_node_id=process.id,
        organisation_id=organisation_id,
        direction="outgoing",
        max_depth=2,
        include_global=True,
    )
    reached = {n.node_id for n in result.nodes}
    assert global_mat.id in reached
    assert any(n.is_global for n in result.nodes)


def test_traversal_relationship_type_filter(db_session, organisation_id):
    rel_service = GraphRelationshipService(session=db_session)
    facility = _node(
        db_session,
        entity_type=GraphNodeType.FACILITY,
        org_id=organisation_id,
        name="Plant",
    )
    process = _node(
        db_session,
        entity_type=GraphNodeType.INDUSTRIAL_PROCESS,
        org_id=organisation_id,
        name="Kiln",
    )
    material = _node(
        db_session,
        entity_type=GraphNodeType.RAW_MATERIAL,
        org_id=organisation_id,
        name="Coal",
    )

    rel_service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    rel_service.create_relationship(
        source_node_id=process.id,
        target_node_id=material.id,
        relationship_type="USES_INPUT",
        organisation_id=organisation_id,
        actor_user_id=None,
    )

    traversal = GraphTraversalService(db_session)
    result = traversal.traverse(
        start_node_id=facility.id,
        organisation_id=organisation_id,
        direction="outgoing",
        max_depth=2,
        relationship_types=["OPERATES_PROCESS"],
    )
    reached = {n.node_id for n in result.nodes}
    assert process.id in reached
    assert material.id not in reached
