"""Batch 04: Facility tests."""

from __future__ import annotations

import uuid

from app.core.exceptions import NotFoundError
from app.modules.knowledge_graph.models.enums import (
    FacilityDataSource,
    FacilityVerificationStatus,
)
from app.modules.knowledge_graph.services.facility_service import FacilityService


def test_create_facility(db_session, organisation_id):
    service = FacilityService(db_session)

    facility = service.create_facility(
        organisation_id=organisation_id,
        name="Thermal Power Plant A",
        facility_type="POWER_PLANT",
        industrial_sector="Energy",
        city="Ludhiana",
        country="IN",
        data_source=FacilityDataSource.USER_ENTERED,
        actor_user_id=None,
    )
    assert facility.id is not None
    assert facility.organisation_id == organisation_id
    assert facility.verification_status == FacilityVerificationStatus.UNVERIFIED
    assert facility.data_source == FacilityDataSource.USER_ENTERED


def test_facility_data_source_not_silently_promoted(db_session, organisation_id):
    service = FacilityService(db_session)

    extracted = service.create_facility(
        organisation_id=organisation_id,
        name="Extracted Facility",
        data_source=FacilityDataSource.DOCUMENT_EXTRACTED,
        verification_status=FacilityVerificationStatus.UNVERIFIED,
        actor_user_id=None,
    )
    assert extracted.data_source == FacilityDataSource.DOCUMENT_EXTRACTED
    assert extracted.verification_status == FacilityVerificationStatus.UNVERIFIED

    updated = service.update_facility(
        facility_id=extracted.id,
        organisation_id=organisation_id,
        verification_status=FacilityVerificationStatus.VERIFIED,
        actor_user_id=None,
    )
    assert updated.verification_status == FacilityVerificationStatus.VERIFIED
    assert updated.data_source == FacilityDataSource.DOCUMENT_EXTRACTED


def test_get_facility_enforces_organisation(db_session, organisation_id):
    service = FacilityService(db_session)
    other_org = uuid.uuid4()

    facility = service.create_facility(
        organisation_id=organisation_id,
        name="Org Facility",
        actor_user_id=None,
    )
    try:
        service.get_facility(facility_id=facility.id, organisation_id=other_org)
        raise AssertionError("Expected NotFoundError for cross-org facility")
    except NotFoundError:
        pass


def test_list_and_count_facilities(db_session, organisation_id):
    service = FacilityService(db_session)
    for i in range(3):
        service.create_facility(
            organisation_id=organisation_id,
            name=f"Facility {i}",
            actor_user_id=None,
        )
    facilities = service.list_facilities(organisation_id=organisation_id)
    assert len(facilities) == 3
    assert service.count_facilities(organisation_id=organisation_id) == 3


def test_facility_set_verification(db_session, organisation_id):
    service = FacilityService(db_session)
    facility = service.create_facility(
        organisation_id=organisation_id,
        name="Facility",
        actor_user_id=None,
    )
    updated = service.set_verification(
        facility_id=facility.id,
        organisation_id=organisation_id,
        verification_status=FacilityVerificationStatus.VERIFIED,
        actor_user_id=None,
    )
    assert updated.verification_status == FacilityVerificationStatus.VERIFIED
