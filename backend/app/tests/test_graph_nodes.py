"""Batch 04: Graph node tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.knowledge_graph.models.graph_node import GraphNode
from app.modules.knowledge_graph.services.graph_node_service import GraphNodeService


def test_register_node_creates_stable_identity(db_session, organisation_id):
    service = GraphNodeService(db_session)
    entity_id = uuid.uuid4()

    node = service.register_node(
        entity_type="FACILITY",
        entity_id=entity_id,
        display_name="Test Facility",
        organisation_id=organisation_id,
        source_type="USER_ENTERED",
    )
    assert node.id is not None
    assert node.entity_type == "FACILITY"
    assert node.entity_id == entity_id
    assert node.node_status == "ACTIVE"


def test_register_node_duplicate_rejected(db_session, organisation_id):
    service = GraphNodeService(db_session)
    entity_id = uuid.uuid4()

    service.register_node(
        entity_type="FACILITY",
        entity_id=entity_id,
        display_name="Facility One",
        organisation_id=organisation_id,
    )
    try:
        service.register_node(
            entity_type="FACILITY",
            entity_id=entity_id,
            display_name="Facility Two",
            organisation_id=organisation_id,
        )
        raise AssertionError("Expected ConflictError for duplicate node")
    except ConflictError:
        pass


def test_get_or_register_node_is_idempotent(db_session, organisation_id):
    service = GraphNodeService(db_session)
    entity_id = uuid.uuid4()

    first = service.get_or_register_node(
        entity_type="MATERIAL_CONCEPT",
        entity_id=entity_id,
        display_name="Fly ash",
        organisation_id=organisation_id,
    )
    second = service.get_or_register_node(
        entity_type="MATERIAL_CONCEPT",
        entity_id=entity_id,
        display_name="Fly ash",
        organisation_id=organisation_id,
    )
    assert first.id == second.id


def test_node_organisation_scoping(db_session, organisation_id):
    service = GraphNodeService(db_session)
    node = service.register_node(
        entity_type="FACILITY",
        entity_id=uuid.uuid4(),
        display_name="Org Facility",
        organisation_id=organisation_id,
    )
    fetched = service.get_node(node.id)
    assert fetched.id == node.id


def test_global_reference_node_distinguishable(db_session):
    from app.db.tenant import set_tenant_context

    set_tenant_context(db_session, uuid.uuid4())
    service = GraphNodeService(db_session)
    node = service.register_node(
        entity_type="MATERIAL_CONCEPT",
        entity_id=uuid.uuid4(),
        display_name="Global Fly Ash",
        organisation_id=None,
        source_type="GLOBAL_REFERENCE",
    )
    assert node.organisation_id is None
    assert node.is_global_reference is True


def test_node_status_values(db_session, organisation_id):
    service = GraphNodeService(db_session)
    for status in ("ACTIVE", "INACTIVE", "PROPOSED", "UNDER_REVIEW", "RETIRED"):
        node = service.register_node(
            entity_type="FACILITY",
            entity_id=uuid.uuid4(),
            display_name=f"Facility {status}",
            organisation_id=organisation_id,
            node_status=status,
        )
        assert node.node_status == status


def test_node_repository_list_and_count(db_session, organisation_id):
    from app.modules.knowledge_graph.repositories.graph_node_repository import (
        GraphNodeRepository,
    )

    repo = GraphNodeRepository(db_session)
    for i in range(3):
        repo.add(
            GraphNode(
                entity_type="FACILITY",
                entity_id=uuid.uuid4(),
                organisation_id=organisation_id,
                display_name=f"Facility {i}",
                node_status="ACTIVE",
                source_type="USER_ENTERED",
            )
        )
    db_session.flush()

    nodes = repo.list_nodes(organisation_id=organisation_id)
    assert len(nodes) == 3
    assert repo.count_nodes(organisation_id=organisation_id) == 3

    repo.add(
        GraphNode(
            entity_type="MATERIAL_CONCEPT",
            entity_id=uuid.uuid4(),
            organisation_id=None,
            display_name="Global concept",
            node_status="ACTIVE",
            source_type="GLOBAL_REFERENCE",
        )
    )
    db_session.flush()
    assert repo.count_nodes(organisation_id=organisation_id, include_global=True) == 4


def test_node_status_update_and_retire(db_session, organisation_id):
    service = GraphNodeService(db_session)
    node = service.register_node(
        entity_type="FACILITY",
        entity_id=uuid.uuid4(),
        display_name="Facility",
        organisation_id=organisation_id,
    )
    updated = service.update_node(
        node_id=node.id,
        organisation_id=organisation_id,
        node_status="UNDER_REVIEW",
        actor_user_id=None,
    )
    assert updated.node_status == "UNDER_REVIEW"

    retired = service.retire_node(node_id=node.id, organisation_id=organisation_id)
    assert retired.node_status == "RETIRED"


def test_node_cannot_be_updated_by_wrong_organisation(db_session, organisation_id):
    other_org = uuid.uuid4()
    service = GraphNodeService(db_session)
    node = service.register_node(
        entity_type="FACILITY",
        entity_id=uuid.uuid4(),
        display_name="Facility",
        organisation_id=organisation_id,
    )
    try:
        service.update_node(
            node_id=node.id,
            organisation_id=other_org,
            display_name="Hacked",
            actor_user_id=None,
        )
        raise AssertionError("Expected NotFoundError for cross-org update")
    except NotFoundError:
        pass
