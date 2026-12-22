from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.modules.ingestion.models.document import (
    DocumentFormat,
    DocumentStatus,
    IndustrialDocument,
    ProcessingStatus,
)


class IndustrialDocumentRepository:
    """Tenant-scoped repository: every read includes organisation_id in the WHERE clause."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, document: IndustrialDocument) -> IndustrialDocument:
        self._session.add(document)
        self._session.flush()
        return document

    def get_for_organisation(
        self,
        organisation_id: UUID,
        document_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> IndustrialDocument | None:
        statement = select(IndustrialDocument).where(
            IndustrialDocument.organisation_id == organisation_id,
            IndustrialDocument.id == document_id,
        )
        if not include_deleted:
            statement = statement.where(
                IndustrialDocument.status != DocumentStatus.DELETED
            )
        return self._session.scalar(statement)

    def get_with_uploader(
        self,
        organisation_id: UUID,
        document_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> tuple[IndustrialDocument, str] | None:
        statement = (
            select(IndustrialDocument, User.full_name)
            .join(User, User.id == IndustrialDocument.uploaded_by)
            .where(
                IndustrialDocument.organisation_id == organisation_id,
                IndustrialDocument.id == document_id,
            )
        )
        if not include_deleted:
            statement = statement.where(
                IndustrialDocument.status != DocumentStatus.DELETED
            )
        row = self._session.execute(statement).first()
        if row is None:
            return None
        return row[0], row[1]

    def find_active_by_checksum(
        self, organisation_id: UUID, sha256_checksum: str
    ) -> IndustrialDocument | None:
        statement = select(IndustrialDocument).where(
            IndustrialDocument.organisation_id == organisation_id,
            IndustrialDocument.sha256_checksum == sha256_checksum,
            IndustrialDocument.status != DocumentStatus.DELETED,
        )
        return self._session.scalar(statement)

    def _apply_filters(
        self,
        statement: Any,
        *,
        organisation_id: UUID,
        search: str | None,
        file_format: DocumentFormat | None,
        status: DocumentStatus | None,
        processing_status: ProcessingStatus | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> Any:
        statement = statement.where(
            IndustrialDocument.organisation_id == organisation_id
        )
        if status is None:
            statement = statement.where(
                IndustrialDocument.status != DocumentStatus.DELETED
            )
        else:
            statement = statement.where(IndustrialDocument.status == status)
        if search:
            escaped = (
                search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            statement = statement.where(
                IndustrialDocument.original_filename.ilike(f"%{escaped}%", escape="\\")
            )
        if file_format is not None:
            statement = statement.where(
                IndustrialDocument.detected_format == file_format
            )
        if processing_status is not None:
            statement = statement.where(
                IndustrialDocument.processing_status == processing_status
            )
        if date_from is not None:
            statement = statement.where(IndustrialDocument.created_at >= date_from)
        if date_to is not None:
            statement = statement.where(IndustrialDocument.created_at <= date_to)
        return statement

    def list_with_uploader(
        self,
        *,
        organisation_id: UUID,
        page: int,
        page_size: int,
        search: str | None = None,
        file_format: DocumentFormat | None = None,
        status: DocumentStatus | None = None,
        processing_status: ProcessingStatus | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[tuple[IndustrialDocument, str]], int]:
        sort_columns = {
            "created_at": IndustrialDocument.created_at,
            "original_filename": IndustrialDocument.original_filename,
            "file_size_bytes": IndustrialDocument.file_size_bytes,
            "updated_at": IndustrialDocument.updated_at,
        }
        sort_column = sort_columns.get(sort_by, IndustrialDocument.created_at)
        ordering = sort_column.asc() if sort_order == "asc" else sort_column.desc()

        filters = {
            "organisation_id": organisation_id,
            "search": search,
            "file_format": file_format,
            "status": status,
            "processing_status": processing_status,
            "date_from": date_from,
            "date_to": date_to,
        }
        count_statement = self._apply_filters(
            select(func.count(IndustrialDocument.id)), **filters
        )
        total = int(self._session.scalar(count_statement) or 0)

        items_statement = self._apply_filters(
            select(IndustrialDocument, User.full_name).join(
                User, User.id == IndustrialDocument.uploaded_by
            ),
            **filters,
        )
        items_statement = (
            items_statement.order_by(ordering, IndustrialDocument.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self._session.execute(items_statement).all()
        return [(row[0], row[1]) for row in rows], total

    def latest_jobs_for_documents(
        self, organisation_id: UUID, document_ids: list[UUID]
    ) -> dict[UUID, Any]:
        if not document_ids:
            return {}
        from app.modules.ingestion.models.job import IngestionJob

        statement = (
            select(IngestionJob)
            .where(
                IngestionJob.organisation_id == organisation_id,
                IngestionJob.document_id.in_(document_ids),
            )
            .order_by(IngestionJob.created_at.desc(), IngestionJob.id.desc())
        )
        latest: dict[UUID, Any] = {}
        for job in self._session.scalars(statement).all():
            latest.setdefault(job.document_id, job)
        return latest

    def hard_delete(self, document: IndustrialDocument) -> None:
        self._session.delete(document)
        self._session.flush()
