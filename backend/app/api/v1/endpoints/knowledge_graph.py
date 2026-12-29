"""Batch 04: Industrial Knowledge Graph API endpoints.

All endpoints are organisation-scoped: the organisation is derived from the
authenticated user's record, never from client input.  Business logic lives in
the knowledge graph services; route handlers handle HTTP only.
"""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict

from app.api.dependencies import CurrentUser, DbSession
from app.core.exceptions import ForbiddenError
from app.modules.knowledge_graph.models.enums import (
    GraphNodeType,
    GraphRelationshipStatus,
    GraphRelationshipType,
    PathwayStatus,
    ResourceFlowType,
)
from app.modules.knowledge_graph.schemas.common import (
    NodeTypeOption,
    RelationshipTypeOption,
)
from app.modules.knowledge_graph.schemas.facility import (
    FacilityCreate,
    FacilityRead,
    FacilityUpdate,
)
from app.modules.knowledge_graph.schemas.graph_node import (
    GraphNodeCreate,
    GraphNodeListItem,
    GraphNodeRead,
    GraphNodeRegisterResponse,
    GraphNodeUpdate,
)
from app.modules.knowledge_graph.schemas.graph_relationship import (
    GraphRelationshipCreate,
    GraphRelationshipRead,
    GraphRelationshipUpdate,
    GraphRelationshipVerify,
)
from app.modules.knowledge_graph.schemas.industrial_process import (
    IndustrialProcessCreate,
    IndustrialProcessRead,
    IndustrialProcessUpdate,
)
from app.modules.knowledge_graph.schemas.resource_flow import (
    FlowTypeOption,
    ResourceFlowCreate,
    ResourceFlowRead,
    ResourceFlowUpdate,
)
from app.modules.knowledge_graph.schemas.symbiosis_pathway import (
    IndustrialSymbiosisPathwayCreate,
    IndustrialSymbiosisPathwayRead,
    IndustrialSymbiosisPathwayUpdate,
    PathwayReview,
    PathwayStageRead,
)
from app.modules.knowledge_graph.services import (
    FacilityService,
    GraphNodeService,
    GraphRelationshipService,
    GraphTraversalService,
    IndustrialProcessService,
    ResourceFlowService,
    SymbiosisPathwayService,
)

router = APIRouter(prefix="/knowledge-graph", tags=["knowledge-graph"])

# Roles permitted to write graph records.
_WRITE_ROLES = None  # resolved at runtime via current_user.role


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _org_id(current_user: CurrentUser) -> UUID:
    return current_user.organisation_id


def _require_write_role(current_user: CurrentUser) -> None:
    from app.models.user import UserRole

    if current_user.role not in (UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR):
        raise ForbiddenError(
            "insufficient_permissions",
            "You do not have permission to modify knowledge graph records.",
        )


def _require_review_role(current_user: CurrentUser) -> None:
    from app.models.user import UserRole

    if current_user.role not in (UserRole.ADMIN, UserRole.ANALYST):
        raise ForbiddenError(
            "insufficient_permissions",
            "Only administrators and analysts may verify or reject relationships.",
        )


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------


@router.post(
    "/nodes",
    response_model=GraphNodeRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a graph node for a domain entity",
)
def create_node(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: GraphNodeCreate,
) -> Any:
    _require_write_role(current_user)
    service = GraphNodeService(session)
    node = service.register_node(
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        display_name=payload.display_name,
        organisation_id=_org_id(current_user)
        if payload.entity_type != GraphNodeType.GLOBAL_REFERENCE
        else None,
        canonical_identifier=payload.canonical_identifier,
        node_status=payload.node_status,
        source_type=payload.source_type,
        description=payload.description,
        actor_user_id=current_user.id,
    )
    return GraphNodeRegisterResponse(node=node, created=True)


@router.get(
    "/nodes",
    response_model=list[GraphNodeListItem],
    summary="List knowledge graph nodes",
)
def list_nodes(
    *,
    session: DbSession,
    current_user: CurrentUser,
    entity_type: Annotated[str | None, Query()] = None,
    node_status: Annotated[str | None, Query()] = None,
    source_type: Annotated[str | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 500,
) -> Any:
    service = GraphNodeService(session)
    nodes = service.list_nodes(
        organisation_id=_org_id(current_user),
        entity_type=entity_type,
        node_status=node_status,
        source_type=source_type,
        search=search,
        limit=page_size,
        offset=(page - 1) * page_size,
        include_global=True,
    )
    return [
        GraphNodeListItem(
            id=n.id,
            entity_type=n.entity_type,
            entity_id=n.entity_id,
            display_name=n.display_name,
            node_status=n.node_status,
            source_type=n.source_type,
            organisation_id=n.organisation_id,
            is_global_reference=n.is_global_reference,
        )
        for n in nodes
    ]


@router.get(
    "/nodes/{node_id}",
    response_model=GraphNodeRead,
    summary="Get a knowledge graph node by id",
)
def get_node(*, session: DbSession, current_user: CurrentUser, node_id: UUID) -> Any:
    service = GraphNodeService(session)
    return service.get_node(node_id, organisation_id=_org_id(current_user))


@router.patch(
    "/nodes/{node_id}",
    response_model=GraphNodeRead,
    summary="Update a knowledge graph node",
)
def update_node(
    *,
    session: DbSession,
    current_user: CurrentUser,
    node_id: UUID,
    payload: GraphNodeUpdate,
) -> Any:
    _require_write_role(current_user)
    service = GraphNodeService(session)
    return service.update_node(
        node_id=node_id,
        organisation_id=_org_id(current_user),
        display_name=payload.display_name,
        canonical_identifier=payload.canonical_identifier,
        node_status=payload.node_status,
        source_type=payload.source_type,
        description=payload.description,
        actor_user_id=current_user.id,
    )


# ---------------------------------------------------------------------------
# Graph relationships
# ---------------------------------------------------------------------------


@router.post(
    "/relationships",
    response_model=GraphRelationshipRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a validated typed graph relationship",
)
def create_relationship(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: GraphRelationshipCreate,
) -> Any:
    _require_write_role(current_user)
    service = GraphRelationshipService(session)
    return service.create_relationship(
        source_node_id=payload.source_node_id,
        target_node_id=payload.target_node_id,
        relationship_type=payload.relationship_type,
        relationship_description=payload.relationship_description,
        organisation_id=_org_id(current_user),
        evidence_record_id=payload.evidence_record_id,
        verification_status=payload.verification_status,
        confidence_metadata=payload.confidence_metadata,
        valid_from=payload.valid_from,
        valid_until=payload.valid_until,
        actor_user_id=current_user.id,
    )


@router.get(
    "/relationships",
    response_model=list[GraphRelationshipRead],
    summary="List graph relationships",
)
def list_relationships(
    *,
    session: DbSession,
    current_user: CurrentUser,
    source_node_id: Annotated[UUID | None, Query()] = None,
    target_node_id: Annotated[UUID | None, Query()] = None,
    relationship_type: Annotated[str | None, Query()] = None,
    relationship_status: Annotated[str | None, Query()] = None,
    verification_status: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 500,
) -> Any:
    service = GraphRelationshipService(session)
    return service.list_relationships(
        organisation_id=_org_id(current_user),
        source_node_id=source_node_id,
        target_node_id=target_node_id,
        relationship_type=relationship_type,
        relationship_status=relationship_status,
        verification_status=verification_status,
        limit=page_size,
        offset=(page - 1) * page_size,
    )


@router.get(
    "/relationships/{relationship_id}",
    response_model=GraphRelationshipRead,
    summary="Get a graph relationship by id",
)
def get_relationship(
    *, session: DbSession, current_user: CurrentUser, relationship_id: UUID
) -> Any:
    service = GraphRelationshipService(session)
    return service.get_relationship(
        relationship_id, organisation_id=_org_id(current_user)
    )


@router.patch(
    "/relationships/{relationship_id}",
    response_model=GraphRelationshipRead,
    summary="Update a graph relationship",
)
def update_relationship(
    *,
    session: DbSession,
    current_user: CurrentUser,
    relationship_id: UUID,
    payload: GraphRelationshipUpdate,
) -> Any:
    _require_write_role(current_user)
    service = GraphRelationshipService(session)
    return service.update_relationship(
        relationship_id=relationship_id,
        organisation_id=_org_id(current_user),
        relationship_description=payload.relationship_description,
        relationship_status=payload.relationship_status,
        verification_status=payload.verification_status,
        confidence_metadata=payload.confidence_metadata,
        valid_from=payload.valid_from,
        valid_until=payload.valid_until,
        actor_user_id=current_user.id,
    )


@router.post(
    "/relationships/{relationship_id}/verify",
    response_model=GraphRelationshipRead,
    summary="Verify a graph relationship",
)
def verify_relationship(
    *,
    session: DbSession,
    current_user: CurrentUser,
    relationship_id: UUID,
    payload: GraphRelationshipVerify | None = None,
) -> Any:
    _require_review_role(current_user)
    service = GraphRelationshipService(session)
    return service.verify_relationship(
        relationship_id=relationship_id,
        organisation_id=_org_id(current_user),
        actor_user_id=current_user.id,
        evidence_record_id=payload.evidence_record_id if payload else None,
    )


@router.post(
    "/relationships/{relationship_id}/reject",
    response_model=GraphRelationshipRead,
    summary="Reject a graph relationship",
)
def reject_relationship(
    *,
    session: DbSession,
    current_user: CurrentUser,
    relationship_id: UUID,
) -> Any:
    _require_review_role(current_user)
    service = GraphRelationshipService(session)
    return service.reject_relationship(
        relationship_id=relationship_id,
        organisation_id=_org_id(current_user),
        actor_user_id=current_user.id,
    )


# ---------------------------------------------------------------------------
# Facilities
# ---------------------------------------------------------------------------


@router.post(
    "/facilities",
    response_model=FacilityRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an industrial facility",
)
def create_facility(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: FacilityCreate,
) -> Any:
    _require_write_role(current_user)
    service = FacilityService(session)
    return service.create_facility(
        organisation_id=_org_id(current_user),
        name=payload.name,
        facility_type=payload.facility_type,
        industrial_sector=payload.industrial_sector,
        address=payload.address,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        latitude=payload.latitude,
        longitude=payload.longitude,
        description=payload.description,
        verification_status=payload.verification_status,
        data_source=payload.data_source,
        status=payload.status,
        actor_user_id=current_user.id,
    )


@router.get(
    "/facilities",
    response_model=list[FacilityRead],
    summary="List facilities",
)
def list_facilities(
    *,
    session: DbSession,
    current_user: CurrentUser,
    facility_type: Annotated[str | None, Query()] = None,
    industrial_sector: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    verification_status: Annotated[str | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 500,
) -> Any:
    service = FacilityService(session)
    return service.list_facilities(
        organisation_id=_org_id(current_user),
        facility_type=facility_type,
        industrial_sector=industrial_sector,
        status=status,
        verification_status=verification_status,
        search=search,
        limit=page_size,
        offset=(page - 1) * page_size,
    )


@router.get(
    "/facilities/{facility_id}",
    response_model=FacilityRead,
    summary="Get a facility by id",
)
def get_facility(
    *, session: DbSession, current_user: CurrentUser, facility_id: UUID
) -> Any:
    service = FacilityService(session)
    return service.get_facility(facility_id, _org_id(current_user))


@router.patch(
    "/facilities/{facility_id}",
    response_model=FacilityRead,
    summary="Update a facility",
)
def update_facility(
    *,
    session: DbSession,
    current_user: CurrentUser,
    facility_id: UUID,
    payload: FacilityUpdate,
) -> Any:
    _require_write_role(current_user)
    service = FacilityService(session)
    return service.update_facility(
        facility_id=facility_id,
        organisation_id=_org_id(current_user),
        name=payload.name,
        facility_type=payload.facility_type,
        industrial_sector=payload.industrial_sector,
        address=payload.address,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        latitude=payload.latitude,
        longitude=payload.longitude,
        status=payload.status,
        description=payload.description,
        verification_status=payload.verification_status,
        data_source=payload.data_source,
        actor_user_id=current_user.id,
    )


@router.get(
    "/facilities/{facility_id}/graph",
    summary="Get the graph neighborhood around a facility",
)
def facility_graph(
    *,
    session: DbSession,
    current_user: CurrentUser,
    facility_id: UUID,
    max_depth: int = Query(default=2, ge=1, le=10),
) -> Any:
    # Ensure the facility exists and is accessible.
    facility_service = FacilityService(session)
    facility_service.get_facility(facility_id, _org_id(current_user))

    # Register a graph node for the facility if one does not exist, then traverse.
    node_service = GraphNodeService(session)
    node = node_service.get_or_register_node(
        entity_type=GraphNodeType.FACILITY,
        entity_id=facility_id,
        display_name=facility_service.get_facility(
            facility_id, _org_id(current_user)
        ).name,
        organisation_id=_org_id(current_user),
        actor_user_id=current_user.id,
    )

    traversal = GraphTraversalService(session)
    result = traversal.traverse(
        start_node_id=node.id,
        organisation_id=_org_id(current_user),
        direction="both",
        max_depth=max_depth,
        include_global=True,
    )
    return result.to_dict()


# ---------------------------------------------------------------------------
# Industrial processes
# ---------------------------------------------------------------------------


@router.post(
    "/processes",
    response_model=IndustrialProcessRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an industrial process",
)
def create_process(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: IndustrialProcessCreate,
) -> Any:
    _require_write_role(current_user)
    service = IndustrialProcessService(session)
    return service.create_process(
        organisation_id=_org_id(current_user),
        facility_id=payload.facility_id,
        process_code=payload.process_code,
        process_name=payload.process_name,
        process_category=payload.process_category,
        description=payload.description,
        industrial_sector=payload.industrial_sector,
        status=payload.status,
        process_version=payload.process_version,
        evidence_reference=payload.evidence_reference,
        actor_user_id=current_user.id,
    )


@router.get(
    "/processes",
    response_model=list[IndustrialProcessRead],
    summary="List industrial processes",
)
def list_processes(
    *,
    session: DbSession,
    current_user: CurrentUser,
    facility_id: Annotated[UUID | None, Query()] = None,
    process_category: Annotated[str | None, Query()] = None,
    industrial_sector: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 500,
) -> Any:
    service = IndustrialProcessService(session)
    return service.list_processes(
        organisation_id=_org_id(current_user),
        facility_id=facility_id,
        process_category=process_category,
        industrial_sector=industrial_sector,
        status=status,
        limit=page_size,
        offset=(page - 1) * page_size,
    )


@router.get(
    "/processes/{process_id}",
    response_model=IndustrialProcessRead,
    summary="Get an industrial process by id",
)
def get_process(
    *, session: DbSession, current_user: CurrentUser, process_id: UUID
) -> Any:
    service = IndustrialProcessService(session)
    return service.get_process(process_id, _org_id(current_user))


@router.patch(
    "/processes/{process_id}",
    response_model=IndustrialProcessRead,
    summary="Update an industrial process",
)
def update_process(
    *,
    session: DbSession,
    current_user: CurrentUser,
    process_id: UUID,
    payload: IndustrialProcessUpdate,
) -> Any:
    _require_write_role(current_user)
    service = IndustrialProcessService(session)
    return service.update_process(
        process_id=process_id,
        organisation_id=_org_id(current_user),
        process_code=payload.process_code,
        process_name=payload.process_name,
        process_category=payload.process_category,
        description=payload.description,
        industrial_sector=payload.industrial_sector,
        status=payload.status,
        process_version=payload.process_version,
        evidence_reference=payload.evidence_reference,
        actor_user_id=current_user.id,
    )


@router.get(
    "/processes/{process_id}/inputs-outputs",
    summary="Get process input/output relationships",
)
def process_inputs_outputs(
    *,
    session: DbSession,
    current_user: CurrentUser,
    process_id: UUID,
) -> Any:
    # Ensure process exists and is accessible.
    process_service = IndustrialProcessService(session)
    process_service.get_process(process_id, _org_id(current_user))

    relationship_service = GraphRelationshipService(session)
    inputs = relationship_service.outgoing(
        node_id=process_id,
        organisation_id=_org_id(current_user),
        relationship_type="USES_INPUT",
        limit=100,
        offset=0,
    )
    outputs = relationship_service.outgoing(
        node_id=process_id,
        organisation_id=_org_id(current_user),
        limit=100,
        offset=0,
    )
    # Filter outputs to generation/transformation relationship types.
    output_types = {
        "GENERATES_OUTPUT",
        "GENERATES_BYPRODUCT",
        "GENERATES_WASTE",
        "RECOVERS",
        "TRANSFORMS",
    }
    output_rels = [r for r in outputs if r.relationship_type in output_types]

    return {
        "process_id": str(process_id),
        "inputs": [
            {
                "relationship_id": str(r.id),
                "target_node_id": str(r.target_node_id),
                "relationship_type": r.relationship_type,
                "relationship_status": r.relationship_status,
                "verification_status": r.verification_status,
            }
            for r in inputs
        ],
        "outputs": [
            {
                "relationship_id": str(r.id),
                "target_node_id": str(r.target_node_id),
                "relationship_type": r.relationship_type,
                "relationship_status": r.relationship_status,
                "verification_status": r.verification_status,
            }
            for r in output_rels
        ],
    }


# ---------------------------------------------------------------------------
# Resource flows
# ---------------------------------------------------------------------------


@router.post(
    "/resource-flows",
    response_model=ResourceFlowRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an industrial resource flow",
)
def create_resource_flow(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: ResourceFlowCreate,
) -> Any:
    _require_write_role(current_user)
    service = ResourceFlowService(session)
    return service.create_flow(
        organisation_id=_org_id(current_user),
        source_facility_id=payload.source_facility_id,
        source_process_id=payload.source_process_id,
        source_material_id=payload.source_material_id,
        destination_facility_id=payload.destination_facility_id,
        destination_process_id=payload.destination_process_id,
        destination_application_id=payload.destination_application_id,
        material_profile_id=payload.material_profile_id,
        batch_reference=payload.batch_reference,
        flow_type=payload.flow_type,
        quantity=payload.quantity,
        quantity_unit=payload.quantity_unit,
        reporting_period=payload.reporting_period,
        flow_status=payload.flow_status,
        evidence_reference=payload.evidence_reference,
        verification_status=payload.verification_status,
        actor_user_id=current_user.id,
    )


@router.get(
    "/resource-flows",
    response_model=list[ResourceFlowRead],
    summary="List resource flows",
)
def list_resource_flows(
    *,
    session: DbSession,
    current_user: CurrentUser,
    source_facility_id: Annotated[UUID | None, Query()] = None,
    source_process_id: Annotated[UUID | None, Query()] = None,
    destination_facility_id: Annotated[UUID | None, Query()] = None,
    destination_process_id: Annotated[UUID | None, Query()] = None,
    destination_application_id: Annotated[UUID | None, Query()] = None,
    material_profile_id: Annotated[UUID | None, Query()] = None,
    flow_type: Annotated[str | None, Query()] = None,
    flow_status: Annotated[str | None, Query()] = None,
    is_potential: Annotated[bool | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 500,
) -> Any:
    service = ResourceFlowService(session)
    return service.list_flows(
        organisation_id=_org_id(current_user),
        source_facility_id=source_facility_id,
        source_process_id=source_process_id,
        destination_facility_id=destination_facility_id,
        destination_process_id=destination_process_id,
        destination_application_id=destination_application_id,
        material_profile_id=material_profile_id,
        flow_type=flow_type,
        flow_status=flow_status,
        is_potential=is_potential,
        limit=page_size,
        offset=(page - 1) * page_size,
    )


@router.get(
    "/resource-flows/{flow_id}",
    response_model=ResourceFlowRead,
    summary="Get a resource flow by id",
)
def get_resource_flow(
    *, session: DbSession, current_user: CurrentUser, flow_id: UUID
) -> Any:
    service = ResourceFlowService(session)
    return service.get_flow(flow_id, _org_id(current_user))


@router.patch(
    "/resource-flows/{flow_id}",
    response_model=ResourceFlowRead,
    summary="Update a resource flow",
)
def update_resource_flow(
    *,
    session: DbSession,
    current_user: CurrentUser,
    flow_id: UUID,
    payload: ResourceFlowUpdate,
) -> Any:
    _require_write_role(current_user)
    service = ResourceFlowService(session)
    return service.update_flow(
        flow_id=flow_id,
        organisation_id=_org_id(current_user),
        quantity=payload.quantity,
        quantity_unit=payload.quantity_unit,
        reporting_period=payload.reporting_period,
        flow_status=payload.flow_status,
        verification_status=payload.verification_status,
        evidence_reference=payload.evidence_reference,
        actor_user_id=current_user.id,
    )


# ---------------------------------------------------------------------------
# Traversal
# ---------------------------------------------------------------------------


class TraverseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_node_id: UUID
    direction: str = "outgoing"
    max_depth: int = 2
    node_types: list[str] | None = None
    relationship_types: list[str] | None = None
    relationship_statuses: list[str] | None = None
    verification_statuses: list[str] | None = None


@router.post(
    "/traverse",
    summary="Bounded graph traversal from a node",
)
def traverse(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: TraverseRequest,
) -> Any:
    traversal = GraphTraversalService(session)
    result = traversal.traverse(
        start_node_id=payload.start_node_id,
        organisation_id=_org_id(current_user),
        direction=payload.direction,
        max_depth=payload.max_depth,
        node_types=payload.node_types,
        relationship_types=payload.relationship_types,
        relationship_statuses=payload.relationship_statuses,
        verification_statuses=payload.verification_statuses,
        include_global=True,
    )
    return result.to_dict()


@router.get(
    "/nodes/{node_id}/connections",
    summary="One-hop connections from a node",
)
def node_connections(
    *,
    session: DbSession,
    current_user: CurrentUser,
    node_id: UUID,
    direction: str = Query(default="outgoing"),
    relationship_type: str | None = Query(default=None),
    relationship_status: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> Any:
    traversal = GraphTraversalService(session)
    return traversal.get_connections(
        node_id=node_id,
        organisation_id=_org_id(current_user),
        direction=direction,
        relationship_type=relationship_type,
        relationship_status=relationship_status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/nodes/{node_id}/evidence",
    summary="Evidence supporting a node",
)
def node_evidence(
    *,
    session: DbSession,
    current_user: CurrentUser,
    node_id: UUID,
) -> Any:
    traversal = GraphTraversalService(session)
    return traversal.get_evidence_for_node(
        node_id=node_id,
        organisation_id=_org_id(current_user),
    )


# ---------------------------------------------------------------------------
# Pathways
# ---------------------------------------------------------------------------


@router.post(
    "/pathways",
    response_model=IndustrialSymbiosisPathwayRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an industrial symbiosis pathway",
)
def create_pathway(
    *,
    session: DbSession,
    current_user: CurrentUser,
    payload: IndustrialSymbiosisPathwayCreate,
) -> Any:
    _require_write_role(current_user)
    service = SymbiosisPathwayService(session)
    stages = [
        {
            "stage_order": s.stage_order,
            "stage_type": s.stage_type,
            "node_id": s.node_id,
            "relationship_id": s.relationship_id,
            "description": s.description,
            "evidence_reference": s.evidence_reference,
            "status": s.status,
        }
        for s in payload.stages
    ]
    return service.create_pathway(
        organisation_id=_org_id(current_user),
        pathway_name=payload.pathway_name,
        starting_node_id=payload.starting_node_id,
        ending_node_id=payload.ending_node_id,
        description=payload.description,
        pathway_status=payload.pathway_status,
        pathway_version=payload.pathway_version,
        evidence_references=payload.evidence_references,
        stages=stages,
        actor_user_id=current_user.id,
    )


@router.get(
    "/pathways",
    response_model=list[IndustrialSymbiosisPathwayRead],
    summary="List industrial symbiosis pathways",
)
def list_pathways(
    *,
    session: DbSession,
    current_user: CurrentUser,
    pathway_status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
) -> Any:
    service = SymbiosisPathwayService(session)
    return service.list_pathways(
        organisation_id=_org_id(current_user),
        pathway_status=pathway_status,
        search=search,
        limit=page_size,
        offset=(page - 1) * page_size,
    )


@router.get(
    "/pathways/{pathway_id}",
    response_model=IndustrialSymbiosisPathwayRead,
    summary="Get an industrial symbiosis pathway by id",
)
def get_pathway(
    *, session: DbSession, current_user: CurrentUser, pathway_id: UUID
) -> Any:
    service = SymbiosisPathwayService(session)
    pathway = service.get_pathway(pathway_id, _org_id(current_user))
    stages = service._pathways.get_stages(pathway_id)
    return {
        **IndustrialSymbiosisPathwayRead.model_validate(pathway).model_dump(),
        "stages": [PathwayStageRead.model_validate(s).model_dump() for s in stages],
    }


@router.patch(
    "/pathways/{pathway_id}",
    response_model=IndustrialSymbiosisPathwayRead,
    summary="Update an industrial symbiosis pathway",
)
def update_pathway(
    *,
    session: DbSession,
    current_user: CurrentUser,
    pathway_id: UUID,
    payload: IndustrialSymbiosisPathwayUpdate,
) -> Any:
    _require_write_role(current_user)
    service = SymbiosisPathwayService(session)
    return service.update_pathway(
        pathway_id=pathway_id,
        organisation_id=_org_id(current_user),
        pathway_name=payload.pathway_name,
        description=payload.description,
        pathway_status=payload.pathway_status,
        pathway_version=payload.pathway_version,
        evidence_references=payload.evidence_references,
        actor_user_id=current_user.id,
    )


@router.post(
    "/pathways/{pathway_id}/review",
    response_model=IndustrialSymbiosisPathwayRead,
    summary="Review an industrial symbiosis pathway",
)
def review_pathway(
    *,
    session: DbSession,
    current_user: CurrentUser,
    pathway_id: UUID,
    payload: PathwayReview,
) -> Any:
    _require_review_role(current_user)
    service = SymbiosisPathwayService(session)
    return service.review_pathway(
        pathway_id=pathway_id,
        organisation_id=_org_id(current_user),
        pathway_status=payload.pathway_status,
        reviewed_by_user_id=current_user.id,
        review_notes=payload.review_notes,
        actor_user_id=current_user.id,
    )


# ---------------------------------------------------------------------------
# Reference metadata (relationship/node types)
# ---------------------------------------------------------------------------


@router.get(
    "/reference/node-types",
    response_model=list[NodeTypeOption],
    summary="List supported graph node types",
)
def node_types() -> Any:
    return [
        NodeTypeOption(value=member.value, label=member.value.replace("_", " ").title())
        for member in GraphNodeType
    ]


@router.get(
    "/reference/relationship-types",
    response_model=list[RelationshipTypeOption],
    summary="Supported relationship types",
)
def relationship_types() -> Any:
    return [
        RelationshipTypeOption(
            value=member.value,
            label=member.value.replace("_", " ").title(),
        )
        for member in GraphRelationshipType
    ]


@router.get(
    "/reference/flow-types",
    response_model=list[FlowTypeOption],
    summary="Supported resource flow types",
)
def flow_types() -> Any:
    potential = {
        ResourceFlowType.POTENTIAL_RESOURCE_FLOW,
    }
    return [
        FlowTypeOption(
            value=member.value,
            label=member.value.replace("_", " ").title(),
            is_potential=member in potential,
        )
        for member in ResourceFlowType
    ]


@router.get(
    "/reference/pathway-statuses",
    response_model=list[str],
    summary="Supported pathway statuses",
)
def pathway_statuses() -> Any:
    return [member.value for member in PathwayStatus]


@router.get(
    "/reference/relationship-statuses",
    response_model=list[str],
    summary="Supported relationship statuses",
)
def relationship_statuses() -> Any:
    return [member.value for member in GraphRelationshipStatus]


__all__ = ["router"]
