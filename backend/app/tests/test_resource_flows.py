"""Batch 04: Resource flow tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.knowledge_graph.models.enums import ResourceFlowType
from app.modules.knowledge_graph.services.facility_service import FacilityService
from app.modules.knowledge_graph.services.resource_flow_service import (
    ResourceFlowService,
)


def _make_facility(session, org_id, name="Facility"):
    service = FacilityService(session)
    return service.create_facility(
        organisation_id=org_id,
        name=name,
        actor_user_id=None,
    )


def test_create_potential_resource_flow(db_session, organisation_id):
    service = ResourceFlowService(db_session)

    flow = service.create_flow(
        organisation_id=organisation_id,
        flow_type=ResourceFlowType.POTENTIAL_RESOURCE_FLOW,
        source_material_id=uuid.uuid4(),
        actor_user_id=None,
    )
    assert flow.id is not None
    assert flow.is_potential is True
    assert flow.is_actual_transfer is False


def test_actual_transfer_without_quantity_allowed(db_session, organisation_id):
    service = ResourceFlowService(db_session)
    source = _make_facility(db_session, organisation_id, "Source Plant")
    dest = _make_facility(db_session, organisation_id, "Dest Plant")

    flow = service.create_flow(
        organisation_id=organisation_id,
        flow_type=ResourceFlowType.ACTUAL_RESOURCE_TRANSFER,
        source_facility_id=source.id,
        destination_facility_id=dest.id,
        source_material_id=uuid.uuid4(),
        actor_user_id=None,
    )
    assert flow.is_actual_transfer is True
    assert flow.has_quantity is False


def test_quantity_requires_unit(db_session, organisation_id):
    service = ResourceFlowService(db_session)

    try:
        service.create_flow(
            organisation_id=organisation_id,
            flow_type=ResourceFlowType.PRODUCT_OUTPUT,
            quantity=100.0,
            quantity_unit=None,
            actor_user_id=None,
        )
        raise AssertionError("Expected ValidationError for quantity without unit")
    except ValidationError:
        pass

    try:
        service.create_flow(
            organisation_id=organisation_id,
            flow_type=ResourceFlowType.PRODUCT_OUTPUT,
            quantity=None,
            quantity_unit="kg",
            actor_user_id=None,
        )
        raise AssertionError("Expected ValidationError for unit without quantity")
    except ValidationError:
        pass


def test_get_flow_enforces_organisation(db_session, organisation_id):
    service = ResourceFlowService(db_session)
    other_org = uuid.uuid4()

    flow = service.create_flow(
        organisation_id=organisation_id,
        flow_type=ResourceFlowType.WASTE_OUTPUT,
        source_facility_id=_make_facility(db_session, organisation_id).id,
        actor_user_id=None,
    )
    try:
        service.get_flow(flow_id=flow.id, organisation_id=other_org)
        raise AssertionError("Expected NotFoundError for cross-org flow")
    except NotFoundError:
        pass
