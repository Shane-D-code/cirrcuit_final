from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.ingestion.models.extraction import (
    EvidenceRecord,
    ExtractedMaterial,
    ExtractedProperty,
    ExtractionResult,
)


class ExtractionResultRepository:
    """Tenant-scoped repository for extraction results."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, result: ExtractionResult) -> ExtractionResult:
        self._session.add(result)
        self._session.flush()
        return result

    def get_for_organisation(
        self, organisation_id: UUID, result_id: UUID
    ) -> ExtractionResult | None:
        return self._session.scalar(
            select(ExtractionResult).where(
                ExtractionResult.organisation_id == organisation_id,
                ExtractionResult.id == result_id,
            )
        )

    def latest_for_document(
        self, organisation_id: UUID, document_id: UUID
    ) -> ExtractionResult | None:
        return self._session.scalar(
            select(ExtractionResult)
            .where(
                ExtractionResult.organisation_id == organisation_id,
                ExtractionResult.document_id == document_id,
            )
            .order_by(ExtractionResult.created_at.desc(), ExtractionResult.id.desc())
        )

    def list_for_document(
        self,
        organisation_id: UUID,
        document_id: UUID,
        *,
        page: int,
        page_size: int,
    ) -> tuple[list[ExtractionResult], int]:
        statement = select(ExtractionResult).where(
            ExtractionResult.organisation_id == organisation_id,
            ExtractionResult.document_id == document_id,
        )
        total = int(
            self._session.scalar(select(func.count()).select_from(statement.subquery()))
            or 0
        )
        statement = (
            statement.order_by(ExtractionResult.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self._session.scalars(statement).all()), total

    def list_materials(
        self, organisation_id: UUID, extraction_result_id: UUID
    ) -> list[ExtractedMaterial]:
        return list(
            self._session.scalars(
                select(ExtractedMaterial).where(
                    ExtractedMaterial.organisation_id == organisation_id,
                    ExtractedMaterial.extraction_result_id == extraction_result_id,
                )
            )
        )

    def list_properties(
        self, organisation_id: UUID, material_id: UUID
    ) -> list[ExtractedProperty]:
        return list(
            self._session.scalars(
                select(ExtractedProperty).where(
                    ExtractedProperty.organisation_id == organisation_id,
                    ExtractedProperty.material_id == material_id,
                )
            )
        )

    def get_evidence_for_organisation(
        self, organisation_id: UUID, evidence_id: UUID
    ) -> EvidenceRecord | None:
        return self._session.scalar(
            select(EvidenceRecord).where(
                EvidenceRecord.organisation_id == organisation_id,
                EvidenceRecord.id == evidence_id,
            )
        )


__all__ = ["ExtractionResultRepository"]
