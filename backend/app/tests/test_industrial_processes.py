"""Batch 04: Industrial process tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import NotFoundError
from app.modules.knowledge_graph.services.facility_service import FacilityService
from app.modules.knowledge_graph.services.industrial_process_service import (
    IndustrialProcessService,
)


def test_create_process_at_facility(db_session, organisation_id):
    facility_service = FacilityService(db_session)
    process_service = IndustrialProcessService(db_session)

    facility = facility_service.create_facility(
        organisation_id=organisation_id,
        name="Cement Plant",
        actor_user_id=None,
    )

    process = process_service.create_process(
        organisation_id=organisation_id,
        facility_id=facility.id,
        process_code="KILN-01",
        process_name="Rotary Kiln",
        process_category="THERMAL_PROCESSING",
        industrial_sector="Cement",
        actor_user_id=None,
    )
    assert process.id is not None
    assert process.facility_id == facility.id
    assert process.organisation_id == organisation_id
    assert process.process_version == "1.0"


def test_process_version_history_preserved(db_session, organisation_id):
    facility_service = FacilityService(db_session)
    process_service = IndustrialProcessService(db_session)

    facility = facility_service.create_facility(
        organisation_id=organisation_id,
        name="Plant",
        actor_user_id=None,
    )
    process = process_service.create_process(
        organisation_id=organisation_id,
        facility_id=facility.id,
        process_code="KILN-01",
        process_name="Rotary Kiln",
        process_category="THERMAL_PROCESSING",
        actor_user_id=None,
    )

    assert len(process.versions) == 1
    assert process.versions[0].version_number == 1


def test_get_process_enforces_organisation(db_session, organisation_id):
    facility_service = FacilityService(db_session)
    process_service = IndustrialProcessService(db_session)
    other_org = uuid.uuid4()

    facility = facility_service.create_facility(
        organisation_id=organisation_id,
        name="Plant",
        actor_user_id=None,
    )
    process = process_service.create_process(
        organisation_id=organisation_id,
        facility_id=facility.id,
        process_code="P-01",
        process_name="Process",
        actor_user_id=None,
    )
    try:
        process_service.get_process(process_id=process.id, organisation_id=other_org)
        raise AssertionError("Expected NotFoundError for cross-org process")
    except NotFoundError:
        pass


def test_list_processes_by_category(db_session, organisation_id):
    facility_service = FacilityService(db_session)
    process_service = IndustrialProcessService(db_session)

    facility = facility_service.create_facility(
        organisation_id=organisation_id,
        name="Plant",
        actor_user_id=None,
    )
    process_service.create_process(
        organisation_id=organisation_id,
        facility_id=facility.id,
        process_code="KILN-01",
        process_name="Rotary Kiln",
        process_category="THERMAL_PROCESSING",
        actor_user_id=None,
    )
    process_service.create_process(
        organisation_id=organisation_id,
        facility_id=facility.id,
        process_code="SEP-01",
        process_name="Separator",
        process_category="MECHANICAL_SEPARATION",
        actor_user_id=None,
    )

    thermal = process_service.list_processes(
        organisation_id=organisation_id, process_category="THERMAL_PROCESSING"
    )
    assert len(thermal) == 1
