"""Repositories for Phase 9E predictive exchange intelligence."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.ml_intelligence.models.predictive_exchange import (
    ConversionPrediction,
    CostEstimate,
    ExchangeOpportunity,
    FulfilmentRiskAssessment,
    PredictiveAlert,
)


class ExchangeOpportunityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ExchangeOpportunity | None:
        record = self._session.get(ExchangeOpportunity, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        opportunity_type: str | None = None,
        opportunity_status: str | None = None,
        material_concept_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ExchangeOpportunity]:
        stmt = select(ExchangeOpportunity).where(
            or_(
                ExchangeOpportunity.organisation_id.is_(None),
                ExchangeOpportunity.organisation_id == organisation_id,
            )
        )
        if opportunity_type is not None:
            stmt = stmt.where(ExchangeOpportunity.opportunity_type == opportunity_type)
        if opportunity_status is not None:
            stmt = stmt.where(
                ExchangeOpportunity.opportunity_status == opportunity_status
            )
        if material_concept_id is not None:
            stmt = stmt.where(
                ExchangeOpportunity.material_concept_id == material_concept_id
            )
        stmt = (
            stmt.order_by(ExchangeOpportunity.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def count(
        self,
        organisation_id: uuid.UUID | None,
        **filters: Any,
    ) -> int:
        stmt = select(func.count(ExchangeOpportunity.id)).where(
            or_(
                ExchangeOpportunity.organisation_id.is_(None),
                ExchangeOpportunity.organisation_id == organisation_id,
            )
        )
        for column, value in filters.items():
            if hasattr(ExchangeOpportunity, column) and value is not None:
                stmt = stmt.where(getattr(ExchangeOpportunity, column) == value)
        return self._session.scalar(stmt) or 0

    def add(self, record: ExchangeOpportunity) -> ExchangeOpportunity:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: ExchangeOpportunity) -> ExchangeOpportunity:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(
        record: ExchangeOpportunity, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class ConversionPredictionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> ConversionPrediction | None:
        record = self._session.get(ConversionPrediction, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        listing_id: uuid.UUID | None = None,
        target_stage: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ConversionPrediction]:
        stmt = select(ConversionPrediction).where(
            or_(
                ConversionPrediction.organisation_id.is_(None),
                ConversionPrediction.organisation_id == organisation_id,
            )
        )
        if listing_id is not None:
            stmt = stmt.where(ConversionPrediction.listing_id == listing_id)
        if target_stage is not None:
            stmt = stmt.where(ConversionPrediction.target_stage == target_stage)
        stmt = (
            stmt.order_by(ConversionPrediction.prediction_timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: ConversionPrediction) -> ConversionPrediction:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(
        record: ConversionPrediction, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class FulfilmentRiskAssessmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> FulfilmentRiskAssessment | None:
        record = self._session.get(FulfilmentRiskAssessment, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        order_id: uuid.UUID | None = None,
        shipment_id: uuid.UUID | None = None,
        risk_type: str | None = None,
        risk_level: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[FulfilmentRiskAssessment]:
        stmt = select(FulfilmentRiskAssessment).where(
            or_(
                FulfilmentRiskAssessment.organisation_id.is_(None),
                FulfilmentRiskAssessment.organisation_id == organisation_id,
            )
        )
        if order_id is not None:
            stmt = stmt.where(FulfilmentRiskAssessment.order_id == order_id)
        if shipment_id is not None:
            stmt = stmt.where(FulfilmentRiskAssessment.shipment_id == shipment_id)
        if risk_type is not None:
            stmt = stmt.where(FulfilmentRiskAssessment.risk_type == risk_type)
        if risk_level is not None:
            stmt = stmt.where(FulfilmentRiskAssessment.risk_level == risk_level)
        stmt = (
            stmt.order_by(FulfilmentRiskAssessment.assessment_timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: FulfilmentRiskAssessment) -> FulfilmentRiskAssessment:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(
        record: FulfilmentRiskAssessment, organisation_id: uuid.UUID | None
    ) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class CostEstimateRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> CostEstimate | None:
        record = self._session.get(CostEstimate, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        supply_listing_id: uuid.UUID | None = None,
        demand_listing_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[CostEstimate]:
        stmt = select(CostEstimate).where(
            or_(
                CostEstimate.organisation_id.is_(None),
                CostEstimate.organisation_id == organisation_id,
            )
        )
        if supply_listing_id is not None:
            stmt = stmt.where(CostEstimate.supply_listing_id == supply_listing_id)
        if demand_listing_id is not None:
            stmt = stmt.where(CostEstimate.demand_listing_id == demand_listing_id)
        stmt = stmt.order_by(CostEstimate.created_at.desc()).offset(offset).limit(limit)
        return list(self._session.scalars(stmt).all())

    def add(self, record: CostEstimate) -> CostEstimate:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(record: CostEstimate, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id


class PredictiveAlertRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self,
        record_id: uuid.UUID,
        organisation_id: uuid.UUID | None,
    ) -> PredictiveAlert | None:
        record = self._session.get(PredictiveAlert, record_id)
        if record is None:
            return None
        if not self._visible(record, organisation_id):
            return None
        return record

    def list(
        self,
        organisation_id: uuid.UUID | None,
        alert_type: str | None = None,
        severity: str | None = None,
        alert_status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PredictiveAlert]:
        stmt = select(PredictiveAlert).where(
            or_(
                PredictiveAlert.organisation_id.is_(None),
                PredictiveAlert.organisation_id == organisation_id,
            )
        )
        if alert_type is not None:
            stmt = stmt.where(PredictiveAlert.alert_type == alert_type)
        if severity is not None:
            stmt = stmt.where(PredictiveAlert.severity == severity)
        if alert_status is not None:
            stmt = stmt.where(PredictiveAlert.alert_status == alert_status)
        stmt = (
            stmt.order_by(PredictiveAlert.created_at.desc()).offset(offset).limit(limit)
        )
        return list(self._session.scalars(stmt).all())

    def add(self, record: PredictiveAlert) -> PredictiveAlert:
        self._session.add(record)
        self._session.flush()
        return record

    def update(self, record: PredictiveAlert) -> PredictiveAlert:
        self._session.add(record)
        self._session.flush()
        return record

    @staticmethod
    def _visible(record: PredictiveAlert, organisation_id: uuid.UUID | None) -> bool:
        if record.organisation_id is None:
            return True
        if organisation_id is None:
            return False
        return record.organisation_id == organisation_id
