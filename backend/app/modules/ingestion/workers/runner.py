from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.malware_scan import MalwareScanRecord
from app.modules.ingestion.models.document import IndustrialDocument, ProcessingStatus
from app.modules.ingestion.models.event import (
    DocumentProcessingEvent,
    ProcessingEventType,
)
from app.modules.ingestion.models.job import (
    IngestionJob,
    IngestionJobStatus,
    validate_job_transition,
)
from app.modules.ingestion.processors.basic import BasicIngestionProcessor
from app.modules.ingestion.processors.errors import ProcessingError
from app.modules.ingestion.repositories.document_repository import (
    IndustrialDocumentRepository,
)
from app.modules.ingestion.repositories.event_repository import (
    DocumentProcessingEventRepository,
)
from app.modules.ingestion.repositories.job_repository import IngestionJobRepository
from app.modules.ingestion.services.extraction_service import ExtractionService
from app.modules.ingestion.storage import DocumentStorage, get_document_storage
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.ingestion.worker")


class IngestionJobRunner:
    """Executes persisted ingestion jobs with bounded retries and explicit transactions."""

    def __init__(
        self,
        session: Session,
        storage: DocumentStorage | None = None,
        processor: BasicIngestionProcessor | None = None,
        extraction_service: ExtractionService | None = None,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._session = session
        self._storage = storage or get_document_storage()
        self._processor = processor or BasicIngestionProcessor(session, self._storage)
        self._extraction_service = extraction_service
        self._jobs = IngestionJobRepository(session)
        self._documents = IndustrialDocumentRepository(session)
        self._events = DocumentProcessingEventRepository(session)
        self._clock = clock or (lambda: datetime.now(UTC))

    def _add_event(
        self,
        job: IngestionJob,
        event_type: ProcessingEventType,
        *,
        stage: str | None,
        message: str | None,
        metadata: dict[str, object] | None = None,
    ) -> None:
        self._events.add(
            DocumentProcessingEvent(
                organisation_id=job.organisation_id,
                document_id=job.document_id,
                job_id=job.id,
                event_type=event_type.value,
                stage=stage,
                message=message,
                event_metadata=metadata or {},
            )
        )

    def _advance_stage(self, job: IngestionJob, stage: str, progress: int) -> None:
        job.current_stage = stage
        job.progress_percentage = progress
        self._session.commit()

    def run_job(self, job_id: UUID) -> IngestionJob | None:
        while True:
            job = self._jobs.claim_for_processing(job_id)
            if job is None:
                # Another worker owns it or it already reached a terminal state.
                return self._jobs.get_by_id(job_id)

            try:
                validate_job_transition(job.status, IngestionJobStatus.RUNNING)
            except ValueError:
                self._session.rollback()
                return self._jobs.get_by_id(job_id)

            now = self._clock()
            job.status = IngestionJobStatus.RUNNING
            job.attempt_count += 1
            if job.started_at is None:
                job.started_at = now
            job.current_stage = "VERIFY_STORAGE"
            job.progress_percentage = 10
            job.error_code = None
            job.error_message = None

            document = self._session.get(IndustrialDocument, job.document_id)
            if document is None or document.organisation_id != job.organisation_id:
                await_failure = ProcessingError(
                    "document_not_found",
                    "The document record for this job no longer exists.",
                    stage="INITIALISE",
                    retryable=False,
                )
                self._session.commit()
                return self._fail_job(job, await_failure, started=time.perf_counter())

            if get_settings().malware_scan_enabled:
                clean_scan_id = self._session.execute(
                    select(MalwareScanRecord.id).where(
                        MalwareScanRecord.document_id == document.id,
                        MalwareScanRecord.organisation_id == document.organisation_id,
                        MalwareScanRecord.status == "CLEAN",
                    )
                ).scalar_one_or_none()
                if clean_scan_id is None:
                    scan_failure = ProcessingError(
                        "malware_scan_required",
                        "Document cannot be processed without a completed clean malware scan.",
                        stage="MALWARE_SCAN",
                        retryable=False,
                    )
                    self._session.commit()
                    return self._fail_job(
                        job, scan_failure, started=time.perf_counter()
                    )

            document.processing_status = ProcessingStatus.PROCESSING
            self._add_event(
                job,
                ProcessingEventType.DOCUMENT_PROCESSING_STARTED,
                stage="VERIFY_STORAGE",
                message="Document processing started.",
                metadata={"attempt_count": job.attempt_count},
            )
            self._session.commit()
            started = time.perf_counter()

            try:
                self._advance_stage(job, "VERIFY_STORAGE", 35)
                metadata = self._processor.verify_storage(job, document)

                self._advance_stage(job, "VERIFY_METADATA", 65)
                self._processor.verify_metadata(job, document, metadata)

                self._advance_stage(job, "REGISTER_INGESTION", 90)
                self._processor.register_success(job, document)

                # Extraction stage: run the scientific extraction pipeline and
                # persist evidence-backed results. Extraction failures degrade
                # the job to PARTIAL rather than failing ingestion itself.
                extraction_result = None
                if self._extraction_service is not None:
                    self._advance_stage(job, "FORMAT_EXTRACTION", 95)
                    try:
                        extraction_result = self._extraction_service.extract_document(
                            actor=None,
                            document_id=document.id,
                            skip_auth=True,
                        )
                        self._advance_stage(job, "PERSIST_EXTRACTION", 99)
                        if extraction_result is not None:
                            try:
                                from app.modules.ingestion.services.extraction_observation_bridge import (
                                    ExtractionObservationBridge,
                                )

                                bridge = ExtractionObservationBridge(
                                    self._session,
                                    organisation_id=job.organisation_id,
                                )
                                bridge.materialize_extraction(
                                    extraction_result.id,
                                    promote_all=False,
                                )
                            except Exception:
                                logger.exception(
                                    "ingestion_job_bridge_degraded",
                                    extra={
                                        "event": "ingestion_job_bridge_degraded",
                                        "job_id": str(job.id),
                                        "document_id": str(document.id),
                                    },
                                )
                    except Exception:
                        logger.exception(
                            "ingestion_job_extraction_degraded",
                            extra={
                                "event": "ingestion_job_extraction_degraded",
                                "job_id": str(job.id),
                                "document_id": str(document.id),
                            },
                        )
                        document.processing_status = ProcessingStatus.PARTIAL

                completed_at = self._clock()
                duration_ms = max(0, int((time.perf_counter() - started) * 1000))
                validate_job_transition(job.status, IngestionJobStatus.COMPLETED)
                job.status = IngestionJobStatus.COMPLETED
                job.progress_percentage = 100
                job.current_stage = "COMPLETED"
                job.completed_at = completed_at
                job.duration_ms = duration_ms
                job.error_code = None
                job.error_message = None
                final_processing = (
                    ProcessingStatus.PARTIAL
                    if document.processing_status is ProcessingStatus.PARTIAL
                    else ProcessingStatus.COMPLETED
                )
                document.processing_status = final_processing
                self._add_event(
                    job,
                    ProcessingEventType.DOCUMENT_PROCESSING_COMPLETED,
                    stage="COMPLETED",
                    message="Document ingestion verification completed.",
                    metadata={
                        "attempt_count": job.attempt_count,
                        "duration_ms": duration_ms,
                        "extraction_result_id": (
                            str(extraction_result.id) if extraction_result else None
                        ),
                    },
                )
                record_audit_event(
                    self._session,
                    organisation_id=job.organisation_id,
                    actor_user_id=None,
                    action="document.ingestion_completed",
                    entity_type="industrial_document",
                    entity_id=document.id,
                    metadata={
                        "job_id": str(job.id),
                        "duration_ms": duration_ms,
                        "attempt_count": job.attempt_count,
                        "extraction_result_id": (
                            str(extraction_result.id) if extraction_result else None
                        ),
                    },
                )
                from app.core.realtime import emit_outbox_and_realtime

                emit_outbox_and_realtime(
                    self._session,
                    organisation_id=job.organisation_id,
                    event_type="document.completed",
                    aggregate_type="industrial_document",
                    aggregate_id=document.id,
                    payload={
                        "document_id": str(document.id),
                        "job_id": str(job.id),
                        "status": final_processing.value,
                        "extraction_result_id": (
                            str(extraction_result.id) if extraction_result else None
                        ),
                    },
                )
                self._session.commit()
                logger.info(
                    "ingestion_job_completed",
                    extra={
                        "event": "ingestion_job_completed",
                        "job_id": str(job.id),
                        "document_id": str(document.id),
                        "duration_ms": duration_ms,
                        "attempt_count": job.attempt_count,
                        "extraction_result_id": (
                            str(extraction_result.id) if extraction_result else None
                        ),
                    },
                )
                return job
            except ProcessingError as exc:
                self._session.rollback()
                reloaded = self._jobs.get_for_update(job.id)
                if reloaded is None:
                    return None
                return self._handle_failure(reloaded, exc, started)
            except Exception:
                logger.exception(
                    "ingestion_job_unexpected_failure",
                    extra={
                        "event": "ingestion_job_unexpected_failure",
                        "job_id": str(job_id),
                    },
                )
                self._session.rollback()
                reloaded = self._jobs.get_for_update(job.id)
                if reloaded is None:
                    return None
                return self._handle_failure(
                    reloaded,
                    ProcessingError(
                        "unexpected_processing_error",
                        "Document processing failed unexpectedly.",
                        stage=reloaded.current_stage or "PROCESSING",
                        retryable=False,
                    ),
                    started,
                )

    def _handle_failure(
        self, job: IngestionJob, error: ProcessingError, started: float
    ) -> IngestionJob | None:
        document = self._session.get(IndustrialDocument, job.document_id)
        duration_ms = max(0, int((time.perf_counter() - started) * 1000))
        if job.status is not IngestionJobStatus.RUNNING:
            self._session.rollback()
            return self._jobs.get_by_id(job.id)

        validate_job_transition(job.status, IngestionJobStatus.FAILED)
        job.status = IngestionJobStatus.FAILED
        job.current_stage = error.stage
        job.error_code = error.code
        job.error_message = error.message
        job.completed_at = self._clock()
        job.duration_ms = duration_ms
        if document is not None:
            document.processing_status = ProcessingStatus.FAILED
        self._add_event(
            job,
            ProcessingEventType.DOCUMENT_PROCESSING_FAILED,
            stage=error.stage,
            message=error.message,
            metadata={
                "error_code": error.code,
                "attempt_count": job.attempt_count,
                "retryable": error.retryable,
                "duration_ms": duration_ms,
            },
        )

        if error.retryable and job.attempt_count < job.max_attempts:
            validate_job_transition(job.status, IngestionJobStatus.QUEUED)
            job.status = IngestionJobStatus.QUEUED
            job.current_stage = "QUEUED"
            job.progress_percentage = 0
            job.completed_at = None
            if document is not None:
                document.processing_status = ProcessingStatus.QUEUED
            self._add_event(
                job,
                ProcessingEventType.DOCUMENT_QUEUED,
                stage="QUEUED",
                message="Document processing failed and was queued for retry.",
                metadata={
                    "error_code": error.code,
                    "attempt_count": job.attempt_count,
                    "max_attempts": job.max_attempts,
                },
            )
            self._session.commit()
            logger.warning(
                "ingestion_job_requeued",
                extra={
                    "event": "ingestion_job_requeued",
                    "job_id": str(job.id),
                    "error_code": error.code,
                    "attempt_count": job.attempt_count,
                },
            )
            return self.run_job(job.id)

        if document is not None:
            record_audit_event(
                self._session,
                organisation_id=job.organisation_id,
                actor_user_id=None,
                action="document.ingestion_failed",
                entity_type="industrial_document",
                entity_id=document.id,
                metadata={
                    "job_id": str(job.id),
                    "error_code": error.code,
                    "attempt_count": job.attempt_count,
                    "duration_ms": duration_ms,
                },
            )
        self._session.commit()
        logger.warning(
            "ingestion_job_failed",
            extra={
                "event": "ingestion_job_failed",
                "job_id": str(job.id),
                "error_code": error.code,
                "attempt_count": job.attempt_count,
            },
        )
        return job

    def _fail_job(
        self, job: IngestionJob, error: ProcessingError, *, started: float
    ) -> IngestionJob | None:
        return self._handle_failure(job, error, started)


def recover_interrupted_jobs(
    session: Session,
    *,
    storage: DocumentStorage | None = None,
) -> list[UUID]:
    """Requeue bounded interrupted RUNNING jobs and mark exhausted jobs as failed.

    Returns queued job IDs that can be scheduled by the worker dispatcher.
    """

    del storage
    jobs = IngestionJobRepository(session)
    documents = IndustrialDocumentRepository(session)
    events = DocumentProcessingEventRepository(session)

    for job_id in jobs.list_running_job_ids():
        job = jobs.get_for_update(job_id)
        if job is None or job.status is not IngestionJobStatus.RUNNING:
            continue
        document = documents.get_for_organisation(
            job.organisation_id, job.document_id, include_deleted=True
        )
        duration_ms = None
        job.completed_at = datetime.now(UTC)
        validate_job_transition(job.status, IngestionJobStatus.FAILED)
        job.status = IngestionJobStatus.FAILED
        job.error_code = "worker_interrupted"
        job.error_message = "Processing was interrupted when the application restarted."
        job.current_stage = "INTERRUPTED"
        job.duration_ms = duration_ms
        events.add(
            DocumentProcessingEvent(
                organisation_id=job.organisation_id,
                document_id=job.document_id,
                job_id=job.id,
                event_type=ProcessingEventType.DOCUMENT_PROCESSING_FAILED.value,
                stage="INTERRUPTED",
                message=job.error_message,
                event_metadata={
                    "error_code": job.error_code,
                    "attempt_count": job.attempt_count,
                    "retryable": True,
                },
            )
        )
        if job.attempt_count < job.max_attempts:
            validate_job_transition(job.status, IngestionJobStatus.QUEUED)
            job.status = IngestionJobStatus.QUEUED
            job.error_code = None
            job.error_message = None
            job.completed_at = None
            job.current_stage = "QUEUED"
            job.progress_percentage = 0
            if document is not None:
                document.processing_status = ProcessingStatus.QUEUED
            events.add(
                DocumentProcessingEvent(
                    organisation_id=job.organisation_id,
                    document_id=job.document_id,
                    job_id=job.id,
                    event_type=ProcessingEventType.DOCUMENT_QUEUED.value,
                    stage="QUEUED",
                    message="Requeued after interrupted worker.",
                    event_metadata={"reason": "worker_interrupted"},
                )
            )
        elif document is not None:
            document.processing_status = ProcessingStatus.FAILED
        session.commit()

    return jobs.list_queued_job_ids()
