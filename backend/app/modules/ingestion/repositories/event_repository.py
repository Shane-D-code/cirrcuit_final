from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.ingestion.models.event import DocumentProcessingEvent


class DocumentProcessingEventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, event: DocumentProcessingEvent) -> DocumentProcessingEvent:
        self._session.add(event)
        self._session.flush()
        return event

    def list_for_document(
        self,
        organisation_id: UUID,
        document_id: UUID,
        *,
        limit: int = 200,
        offset: int = 0,
    ) -> list[DocumentProcessingEvent]:
        statement = (
            select(DocumentProcessingEvent)
            .where(
                DocumentProcessingEvent.organisation_id == organisation_id,
                DocumentProcessingEvent.document_id == document_id,
            )
            .order_by(
                DocumentProcessingEvent.created_at.asc(),
                DocumentProcessingEvent.id.asc(),
            )
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(statement).all())
