"""Batch 04: Graph security / tenancy tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.knowledge_graph.models.enums import GraphNodeType
from app.modules.knowledge_graph.services.graph_node_service import GraphNodeService
from app.modules.knowledge_graph.services.graph_relationship_service import (
    GraphRelationshipService,
)
from app.modules.knowledge_graph.services.graph_traversal_service import (
    GraphTraversalService,
)


def test_cross_tenant_traversal_rejected(db_session, organisation_id):
    from app.models.organisation import Organisation

    other_org = uuid.uuid4()
    db_session.add(
        Organisation(
            id=other_org, name="Other Org", slug=f"other-org-{uuid.uuid4().hex[:8]}"
        )
    )
    db_session.flush()
    node_service = GraphNodeService(session=db_session)

    facility_a = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Org A Facility",
        organisation_id=organisation_id,
    )

    traversal = GraphTraversalService(session=db_session)
    try:
        traversal.traverse(
            start_node_id=facility_a.id,
            organisation_id=other_org,
            direction="outgoing",
            max_depth=2,
        )
        raise AssertionError("Expected NotFoundError for cross-tenant start node")
    except NotFoundError:
        pass


def test_private_facility_not_visible_to_other_org(db_session, organisation_id):
    other_org = uuid.uuid4()
    node_service = GraphNodeService(session=db_session)

    private = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Private Facility",
        organisation_id=organisation_id,
    )
    nodes = node_service.list_nodes(organisation_id=other_org)
    assert all(n.id != private.id for n in nodes)


def test_global_node_shared_across_orgs(db_session, organisation_id):
    other_org = uuid.uuid4()
    node_service = GraphNodeService(session=db_session)

    global_node = node_service.register_node(
        entity_type=GraphNodeType.MATERIAL_CONCEPT,
        entity_id=uuid.uuid4(),
        display_name="Global Fly Ash",
        organisation_id=None,
        source_type="GLOBAL_REFERENCE",
    )
    nodes_a = node_service.list_nodes(
        organisation_id=organisation_id, include_global=True
    )
    nodes_b = node_service.list_nodes(organisation_id=other_org, include_global=True)
    assert any(n.id == global_node.id for n in nodes_a)
    assert any(n.id == global_node.id for n in nodes_b)


def test_relationship_belongs_to_single_org(db_session, organisation_id):
    other_org = uuid.uuid4()
    node_service = GraphNodeService(session=db_session)
    rel_service = GraphRelationshipService(session=db_session)

    facility = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Facility",
        organisation_id=organisation_id,
    )
    process = node_service.register_node(
        entity_type=GraphNodeType.INDUSTRIAL_PROCESS,
        entity_id=uuid.uuid4(),
        display_name="Process",
        organisation_id=organisation_id,
    )
    rel = rel_service.create_relationship(
        source_node_id=facility.id,
        target_node_id=process.id,
        relationship_type="OPERATES_PROCESS",
        organisation_id=organisation_id,
        actor_user_id=None,
    )
    assert rel.organisation_id == organisation_id

    try:
        rel_service.update_relationship(
            relationship_id=rel.id,
            organisation_id=other_org,
            relationship_description="hacked",
            actor_user_id=None,
        )
        raise AssertionError("Expected NotFoundError for cross-org relationship update")
    except NotFoundError:
        pass


def test_graph_node_table_has_unique_entity_constraint(db_session, organisation_id):
    node_service = GraphNodeService(session=db_session)
    entity_id = uuid.uuid4()
    node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=entity_id,
        display_name="First",
        organisation_id=organisation_id,
    )
    try:
        node_service.register_node(
            entity_type=GraphNodeType.FACILITY,
            entity_id=entity_id,
            display_name="Second",
            organisation_id=organisation_id,
        )
        raise AssertionError("Expected conflict for duplicate entity node")
    except ConflictError:
        pass
