from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.ingestion.models.job import (
    IngestionJob,
    IngestionJobStatus,
    IngestionJobType,
)


class IngestionJobRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, job: IngestionJob) -> IngestionJob:
        self._session.add(job)
        self._session.flush()
        return job

    def get_for_organisation(
        self, organisation_id: UUID, job_id: UUID
    ) -> IngestionJob | None:
        return self._session.scalar(
            select(IngestionJob).where(
                IngestionJob.organisation_id == organisation_id,
                IngestionJob.id == job_id,
            )
        )

    def get_by_id(self, job_id: UUID) -> IngestionJob | None:
        return self._session.get(IngestionJob, job_id)

    def get_for_update(self, job_id: UUID) -> IngestionJob | None:
        return self._session.scalar(
            select(IngestionJob).where(IngestionJob.id == job_id).with_for_update()
        )

    def claim_for_processing(self, job_id: UUID) -> IngestionJob | None:
        """Atomically claim a QUEUED job so two workers cannot run it at the same time.

        A job in RETRY_WAIT state is only claimable once its next_retry_at has passed.
        """
        now = datetime.now(UTC)
        job = self._session.scalar(
            select(IngestionJob)
            .where(IngestionJob.id == job_id)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return None
        if job.status is not IngestionJobStatus.QUEUED:
            return None
        if job.next_retry_at is not None and job.next_retry_at > now:
            return None
        return job

    def get_for_document_for_organisation(
        self, organisation_id: UUID, document_id: UUID, job_id: UUID
    ) -> IngestionJob | None:
        return self._session.scalar(
            select(IngestionJob).where(
                IngestionJob.organisation_id == organisation_id,
                IngestionJob.document_id == document_id,
                IngestionJob.id == job_id,
            )
        )

    def _apply_filters(
        self,
        statement: object,
        *,
        organisation_id: UUID,
        document_id: UUID | None,
        status: IngestionJobStatus | None,
        job_type: IngestionJobType | None,
    ) -> object:
        statement = statement.where(  # type: ignore[union-attr]
            IngestionJob.organisation_id == organisation_id
        )
        if document_id is not None:
            statement = statement.where(  # type: ignore[union-attr]
                IngestionJob.document_id == document_id
            )
        if status is not None:
            statement = statement.where(  # type: ignore[union-attr]
                IngestionJob.status == status
            )
        if job_type is not None:
            statement = statement.where(  # type: ignore[union-attr]
                IngestionJob.job_type == job_type
            )
        return statement

    def list_for_organisation(
        self,
        *,
        organisation_id: UUID,
        page: int,
        page_size: int,
        document_id: UUID | None = None,
        status: IngestionJobStatus | None = None,
        job_type: IngestionJobType | None = None,
    ) -> tuple[list[IngestionJob], int]:
        filters = {
            "organisation_id": organisation_id,
            "document_id": document_id,
            "status": status,
            "job_type": job_type,
        }
        total = int(
            self._session.scalar(
                self._apply_filters(select(func.count(IngestionJob.id)), **filters)
            )
            or 0
        )
        statement = self._apply_filters(select(IngestionJob), **filters)
        statement = (  # type: ignore[union-attr]
            statement.order_by(IngestionJob.created_at.desc(), IngestionJob.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self._session.scalars(statement).all()), total  # type: ignore[arg-type]

    def list_running_job_ids(self) -> list[UUID]:
        return list(
            self._session.scalars(
                select(IngestionJob.id).where(
                    IngestionJob.status == IngestionJobStatus.RUNNING
                )
            ).all()
        )

    def list_queued_job_ids(self) -> list[UUID]:
        """Return QUEUED job IDs that are due for processing.

        RETRY_WAIT jobs whose next_retry_at is in the future are excluded.
        """
        now = datetime.now(UTC)
        return list(
            self._session.scalars(
                select(IngestionJob.id)
                .where(
                    IngestionJob.status == IngestionJobStatus.QUEUED,
                    (IngestionJob.next_retry_at.is_(None))
                    | (IngestionJob.next_retry_at <= now),
                )
                .order_by(IngestionJob.created_at.asc())
            ).all()
        )
