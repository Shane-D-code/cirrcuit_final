"""Repositories for Phase 9D resource recovery intelligence."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.models.resource_recovery import (
    ProcessingRequirement,
    RecommendationReview,
    ResourceRecoveryOpportunity,
)


class ResourceRecoveryOpportunityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ResourceRecoveryOpportunity | None:
        record = self._session.get(ResourceRecoveryOpportunity, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        material_profile_id: uuid.UUID | None = None,
        opportunity_status: str | None = None,
        target_application_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ResourceRecoveryOpportunity]:
        stmt = select(ResourceRecoveryOpportunity).where(
            or_(
                ResourceRecoveryOpportunity.organisation_id.is_(None),
                ResourceRecoveryOpportunity.organisation_id == organisation_id,
            )
        )
        if material_profile_id is not None:
            stmt = stmt.where(
                ResourceRecoveryOpportunity.material_profile_id == material_profile_id
            )
        if opportunity_status is not None:
            stmt = stmt.where(
                ResourceRecoveryOpportunity.opportunity_status == opportunity_status
            )
        if target_application_id is not None:
            stmt = stmt.where(
                ResourceRecoveryOpportunity.target_application_id
                == target_application_id
            )
        stmt = (
            stmt.order_by(ResourceRecoveryOpportunity.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ResourceRecoveryOpportunity.id)).where(
            or_(
                ResourceRecoveryOpportunity.organisation_id.is_(None),
                ResourceRecoveryOpportunity.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(ResourceRecoveryOpportunity, column) and value is not None:
                stmt = stmt.where(getattr(ResourceRecoveryOpportunity, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, record: ResourceRecoveryOpportunity) -> ResourceRecoveryOpportunity:
        self._session.add(record)
        self._session.flush()
        return record

    def update(
        self, record: ResourceRecoveryOpportunity
    ) -> ResourceRecoveryOpportunity:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(
        record: ResourceRecoveryOpportunity, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class RecommendationReviewRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> RecommendationReview | None:
        record = self._session.get(RecommendationReview, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        opportunity_id: uuid.UUID | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RecommendationReview]:
        stmt = select(RecommendationReview).where(
            or_(
                RecommendationReview.organisation_id.is_(None),
                RecommendationReview.organisation_id == organisation_id,
            )
        )
        if opportunity_id is not None:
            stmt = stmt.where(RecommendationReview.opportunity_id == opportunity_id)
        if review_status is not None:
            stmt = stmt.where(RecommendationReview.review_status == review_status)
        stmt = (
            stmt.order_by(RecommendationReview.reviewed_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: RecommendationReview) -> RecommendationReview:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(
        record: RecommendationReview, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class ProcessingRequirementRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ProcessingRequirement | None:
        record = self._session.get(ProcessingRequirement, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        material_category: str | None = None,
        processing_category: str | None = None,
        review_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ProcessingRequirement]:
        stmt = select(ProcessingRequirement).where(
            or_(
                ProcessingRequirement.organisation_id.is_(None),
                ProcessingRequirement.organisation_id == organisation_id,
            )
        )
        if material_category is not None:
            stmt = stmt.where(
                ProcessingRequirement.material_category == material_category
            )
        if processing_category is not None:
            stmt = stmt.where(
                ProcessingRequirement.processing_category == processing_category
            )
        if review_status is not None:
            stmt = stmt.where(ProcessingRequirement.review_status == review_status)
        stmt = (
            stmt.order_by(ProcessingRequirement.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: ProcessingRequirement) -> ProcessingRequirement:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(
        record: ProcessingRequirement, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id
