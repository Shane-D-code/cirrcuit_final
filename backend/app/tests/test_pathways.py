"""Batch 04: Industrial symbiosis pathway tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import NotFoundError
from app.modules.knowledge_graph.models.enums import GraphNodeType, PathwayStatus
from app.modules.knowledge_graph.services.graph_node_service import GraphNodeService
from app.modules.knowledge_graph.services.symbiosis_pathway_service import (
    SymbiosisPathwayService,
)


def test_create_pathway_with_stages(db_session, organisation_id):
    node_service = GraphNodeService(db_session)
    pathway_service = SymbiosisPathwayService(db_session)

    start = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Steel Plant",
        organisation_id=organisation_id,
        source_type="USER_ENTERED",
    )
    end = node_service.register_node(
        entity_type=GraphNodeType.INDUSTRIAL_APPLICATION,
        entity_id=uuid.uuid4(),
        display_name="Cement Production",
        organisation_id=organisation_id,
        source_type="GLOBAL_REFERENCE",
    )

    pathway = pathway_service.create_pathway(
        organisation_id=organisation_id,
        pathway_name="Steel Slag to Cement",
        starting_node_id=start.id,
        ending_node_id=end.id,
        description="Recover steel slag for cement use.",
        stages=[
            {
                "stage_order": 1,
                "stage_type": "MATERIAL_GENERATION",
                "description": "Steel making generates slag.",
                "status": "PROPOSED",
            },
            {
                "stage_order": 2,
                "stage_type": "POTENTIAL_RECEIVING_APPLICATION",
                "description": "Slag as cement additive.",
                "status": "PROPOSED",
            },
        ],
        actor_user_id=None,
    )
    assert pathway.id is not None
    assert pathway.pathway_status == PathwayStatus.PROPOSED
    assert len(pathway.stages) == 2


def test_pathway_not_auto_verified(db_session, organisation_id):
    node_service = GraphNodeService(db_session)
    pathway_service = SymbiosisPathwayService(db_session)

    start = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Plant",
        organisation_id=organisation_id,
    )
    end = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Receiver",
        organisation_id=organisation_id,
    )

    pathway = pathway_service.create_pathway(
        organisation_id=organisation_id,
        pathway_name="Pathway",
        starting_node_id=start.id,
        ending_node_id=end.id,
    )
    assert pathway.is_verified is False

    reviewed = pathway_service.review_pathway(
        pathway_id=pathway.id,
        organisation_id=organisation_id,
        pathway_status=PathwayStatus.VERIFIED,
        reviewed_by_user_id=None,
        actor_user_id=None,
    )
    assert reviewed.pathway_status == PathwayStatus.VERIFIED


def test_get_pathway_enforces_organisation(db_session, organisation_id):
    node_service = GraphNodeService(db_session)
    pathway_service = SymbiosisPathwayService(db_session)
    other_org = uuid.uuid4()

    start = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Plant A",
        organisation_id=organisation_id,
    )
    end = node_service.register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=uuid.uuid4(),
        display_name="Plant B",
        organisation_id=organisation_id,
    )
    pathway = pathway_service.create_pathway(
        organisation_id=organisation_id,
        pathway_name="Pathway",
        starting_node_id=start.id,
        ending_node_id=end.id,
    )
    try:
        pathway_service.get_pathway(pathway_id=pathway.id, organisation_id=other_org)
        raise AssertionError("Expected NotFoundError for cross-org pathway")
    except NotFoundError:
        pass
