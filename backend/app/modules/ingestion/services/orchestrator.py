from __future__ import annotations

import logging
import time
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User, UserRole
from app.modules.ingestion.extraction.pipeline import (
    ExtractionPackage,
    ExtractionPipeline,
)
from app.modules.ingestion.extraction.quality_gate import QualityGate
from app.modules.ingestion.extractors.router import ExtractorRouter
from app.modules.ingestion.models.document import (
    DocumentStatus,
    IndustrialDocument,
    ProcessingStatus,
)
from app.modules.ingestion.models.extraction import (
    EvidenceRecord,
    EvidenceType,
    ExtractedMaterial,
    ExtractedProperty,
    ExtractionResult,
    ExtractionStatus,
    ExtractionVersion,
    JobStage,
    JobStageStatus,
    QualityFinding,
    QualityFindingOutcome,
)
from app.modules.ingestion.models.job import (
    IngestionJob,
    IngestionJobStatus,
    validate_job_transition,
)
from app.modules.ingestion.processors.errors import ProcessingError
from app.modules.ingestion.repositories import (
    ExtractionResultRepository,
    IndustrialDocumentRepository,
    IngestionJobRepository,
)
from app.modules.ingestion.repositories.event_repository import (
    DocumentProcessingEventRepository,
)
from app.modules.ingestion.storage import (
    DocumentStorage,
    StorageObjectNotFound,
    get_document_storage,
)
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.ingestion.service.orchestrator")

EXTRACTION_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})

PIPELINE_STAGES: list[str] = [
    "DOCUMENT_VALIDATION",
    "FORMAT_EXTRACTION",
    "TABLE_RECONSTRUCTION",
    "OCR_FALLBACK",
    "SEMANTIC_EXTRACTION",
    "UNIT_NORMALISATION",
    "EVIDENCE_VALIDATION",
    "QUALITY_GATE",
    "PERSIST_EXTRACTION",
]

DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_BASE_BACKOFF_SECONDS = 5.0
DEFAULT_MAX_BACKOFF_SECONDS = 300.0


class OrchestrationError(Exception):
    """Raised when orchestration cannot proceed."""


class IngestionOrchestrator:
    """Coordinates the complete ingestion and extraction lifecycle.

    Manages job state transitions, stage-level execution, retry/recovery with
    bounded exponential backoff, idempotent extraction creation, extraction
    versioning, quality gating, and cooperative cancellation.
    """

    def __init__(
        self,
        session,
        storage: DocumentStorage | None = None,
        router: ExtractorRouter | None = None,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        base_backoff_seconds: float = DEFAULT_BASE_BACKOFF_SECONDS,
        max_backoff_seconds: float = DEFAULT_MAX_BACKOFF_SECONDS,
    ) -> None:
        self._session = session
        self._storage = storage or get_document_storage()
        self._router = router or ExtractorRouter()
        self._pipeline = ExtractionPipeline(self._router)
        self._quality_gate = QualityGate()
        self._jobs = IngestionJobRepository(session)
        self._documents = IndustrialDocumentRepository(session)
        self._events = DocumentProcessingEventRepository(session)
        self._results = ExtractionResultRepository(session)
        self._max_attempts = max_attempts
        self._base_backoff = base_backoff_seconds
        self._max_backoff = max_backoff_seconds

    # ------------------------------------------------------------------ job creation

    def create_extraction_job(
        self,
        actor: User,
        document_id: UUID,
        *,
        pipeline_version: str | None = None,
        force_ocr: bool = False,
    ) -> IngestionJob:
        """Create (or return the active) extraction job for a document.

        Idempotent: if an active (non-terminal) extraction job already exists
        for this document, it is returned instead of creating a duplicate.
        """
        self._require_role(actor)

        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if document.status is DocumentStatus.DELETED:
            raise ConflictError(
                "document_deleted",
                "Cannot extract a soft-deleted document.",
            )

        # Idempotency: return the latest non-terminal job for this document.
        existing_jobs, _ = self._jobs.list_for_organisation(
            organisation_id=actor.organisation_id,
            page=1,
            page_size=1,
            document_id=document_id,
        )
        for job in existing_jobs:
            if job.status in (
                IngestionJobStatus.QUEUED,
                IngestionJobStatus.RUNNING,
                IngestionJobStatus.RETRY_WAIT,
            ):
                logger.info(
                    "Returning existing active job %s for document %s",
                    job.id,
                    document_id,
                )
                return job

        job = IngestionJob(
            id=uuid4(),
            organisation_id=actor.organisation_id,
            document_id=document.id,
            job_type="INGESTION",
            status=IngestionJobStatus.QUEUED,
            progress_percentage=0,
            current_stage="QUEUED",
            attempt_count=0,
            max_attempts=self._max_attempts,
            retry_count=0,
        )
        self._session.add(job)
        self._session.flush()

        self._add_event(
            job,
            "JOB_CREATED",
            stage="QUEUED",
            message="Extraction job created.",
            metadata={
                "document_id": str(document.id),
                "format": document.detected_format.value,
                "pipeline_version": pipeline_version,
                "force_ocr": force_ocr,
            },
        )
        self._session.commit()
        self._session.refresh(job)

        logger.info(
            "extraction_job_created",
            extra={
                "event": "extraction_job_created",
                "job_id": str(job.id),
                "document_id": str(document.id),
            },
        )
        return job

    # ------------------------------------------------------------------ job execution

    def run_job(self, job_id: UUID) -> IngestionJob | None:
        """Execute a job through all pipeline stages.

        Idempotent: running a terminal job returns it unchanged.
        """
        while True:
            job = self._jobs.claim_for_processing(job_id)
            if job is None:
                return self._jobs.get_by_id(job_id)

            # Terminal jobs are not re-executed.
            if job.status in (
                IngestionJobStatus.COMPLETED,
                IngestionJobStatus.PARTIAL,
                IngestionJobStatus.FAILED,
                IngestionJobStatus.CANCELLED,
            ):
                return self._jobs.get_by_id(job_id)

            # RETRY_WAIT jobs become RUNNING after backoff.
            if job.status is IngestionJobStatus.RETRY_WAIT:
                if job.next_retry_at is not None:
                    now = datetime.now(UTC)
                    if job.next_retry_at > now:
                        return self._jobs.get_by_id(job_id)
                job.status = IngestionJobStatus.RUNNING
                job.current_stage = "QUEUED"
                job.progress_percentage = 0
                job.error_code = None
                job.error_message = None
                self._session.commit()
            else:
                validate_job_transition(job.status, IngestionJobStatus.RUNNING)
                job.status = IngestionJobStatus.RUNNING
                job.attempt_count += 1
                if job.started_at is None:
                    job.started_at = datetime.now(UTC)
                job.current_stage = "DOCUMENT_VALIDATION"
                job.progress_percentage = 0
                job.error_code = None
                job.error_message = None
                self._session.commit()

            try:
                return self._execute_stages(job)
            except Exception:
                logger.exception(
                    "orchestrator_job_unexpected_failure",
                    extra={
                        "event": "orchestrator_job_unexpected_failure",
                        "job_id": str(job_id),
                    },
                )
                self._session.rollback()
                reloaded = self._jobs.get_for_update(job_id)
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
                    time.perf_counter(),
                )

    def _execute_stages(self, job: IngestionJob) -> IngestionJob:
        """Run the document through all pipeline stages."""
        document = self._session.get(IndustrialDocument, job.document_id)
        if document is None or document.organisation_id != job.organisation_id:
            return self._handle_failure(
                job,
                ProcessingError(
                    "document_not_found",
                    "The document record for this job no longer exists.",
                    stage="DOCUMENT_VALIDATION",
                    retryable=False,
                ),
                time.perf_counter(),
            )

        started = time.perf_counter()

        try:
            # Stage: DOCUMENT_VALIDATION
            self._advance_job_stage(job, "DOCUMENT_VALIDATION", 0)
            self._validate_document(job, document)
            self._complete_job_stage(job, "DOCUMENT_VALIDATION")

            # Stage: FORMAT_EXTRACTION
            self._advance_job_stage(job, "FORMAT_EXTRACTION", 0)
            package = self._pipeline.run(
                document_id=document.id,
                document_format=document.detected_format,
                storage_key=document.storage_key,
                storage=self._storage,
                force_ocr=False,
            )
            self._complete_job_stage(job, "FORMAT_EXTRACTION")

            # Stages: TABLE_RECONSTRUCTION, OCR_FALLBACK, SEMANTIC_EXTRACTION,
            # UNIT_NORMALISATION, EVIDENCE_VALIDATION are all performed inside
            # the pipeline run above.
            for stage_name in (
                "TABLE_RECONSTRUCTION",
                "OCR_FALLBACK",
                "SEMANTIC_EXTRACTION",
                "UNIT_NORMALISATION",
                "EVIDENCE_VALIDATION",
            ):
                self._advance_job_stage(job, stage_name, 0)
                self._complete_job_stage(job, stage_name)

            # Stage: QUALITY_GATE
            self._advance_job_stage(job, "QUALITY_GATE", 0)
            outcome, findings = self._run_quality_gate(job, document, package)
            self._complete_job_stage(job, "QUALITY_GATE")

            # Stage: PERSIST_EXTRACTION
            self._advance_job_stage(job, "PERSIST_EXTRACTION", 0)
            result = self._persist_extraction(job, document, package, outcome, findings)
            self._complete_job_stage(job, "PERSIST_EXTRACTION")

            # Finalise job.
            completed_at = datetime.now(UTC)
            duration_ms = max(0, int((time.perf_counter() - started) * 1000))

            final_status = (
                IngestionJobStatus.COMPLETED
                if outcome != QualityFindingOutcome.FAIL
                else IngestionJobStatus.PARTIAL
            )
            validate_job_transition(job.status, final_status)
            job.status = final_status
            job.progress_percentage = 100
            job.current_stage = "COMPLETED"
            job.completed_at = completed_at
            job.duration_ms = duration_ms
            job.error_code = None
            job.error_message = None

            document.processing_status = (
                ProcessingStatus.COMPLETED
                if final_status is IngestionJobStatus.COMPLETED
                else ProcessingStatus.PARTIAL
            )

            self._add_event(
                job,
                "JOB_COMPLETED",
                stage="COMPLETED",
                message="Extraction job completed.",
                metadata={
                    "attempt_count": job.attempt_count,
                    "duration_ms": duration_ms,
                    "extraction_result_id": str(result.id),
                    "quality_outcome": outcome,
                },
            )
            record_audit_event(
                self._session,
                organisation_id=job.organisation_id,
                actor_user_id=None,
                action="document.extraction_completed",
                entity_type="extraction_result",
                entity_id=result.id,
                metadata={
                    "job_id": str(job.id),
                    "document_id": str(document.id),
                    "duration_ms": duration_ms,
                    "attempt_count": job.attempt_count,
                    "quality_outcome": outcome,
                },
            )
            self._session.commit()
            return job

        except ProcessingError as exc:
            self._session.rollback()
            return self._handle_failure(job, exc, started)
        except Exception:
            logger.exception(
                "orchestrator_stage_failure",
                extra={
                    "event": "orchestrator_stage_failure",
                    "job_id": str(job.id),
                },
            )
            self._session.rollback()
            reloaded = self._jobs.get_for_update(job.id)
            if reloaded is None:
                return None
            return self._handle_failure(
                reloaded,
                ProcessingError(
                    "stage_processing_error",
                    "A processing stage failed unexpectedly.",
                    stage=job.current_stage or "PROCESSING",
                    retryable=True,
                ),
                time.perf_counter(),
            )

    # ------------------------------------------------------------------ stage helpers

    def _validate_document(
        self, job: IngestionJob, document: IndustrialDocument
    ) -> None:
        if not self._storage.exists(document.storage_key):
            raise ProcessingError(
                "stored_file_missing",
                "The stored original document could not be found.",
                stage="DOCUMENT_VALIDATION",
                retryable=False,
            )
        try:
            metadata = self._storage.get_metadata(document.storage_key)
        except StorageObjectNotFound:
            raise ProcessingError(
                "stored_file_missing",
                "The stored original document could not be verified.",
                stage="DOCUMENT_VALIDATION",
                retryable=False,
            )
        if metadata.size_bytes != document.file_size_bytes:
            raise ProcessingError(
                "stored_size_mismatch",
                "The stored document size does not match registry metadata.",
                stage="DOCUMENT_VALIDATION",
                retryable=False,
            )
        if metadata.sha256_checksum != document.sha256_checksum:
            raise ProcessingError(
                "checksum_mismatch",
                "The stored document checksum does not match registry metadata.",
                stage="DOCUMENT_VALIDATION",
                retryable=False,
            )

    # ------------------------------------------------------------------ quality gate

    def _run_quality_gate(
        self,
        job: IngestionJob,
        document: IndustrialDocument,
        package: ExtractionPackage,
    ) -> tuple[str, list[QualityFinding]]:
        outcome, findings = self._quality_gate.evaluate(package, document)

        for f in findings:
            finding = QualityFinding(
                id=uuid4(),
                extraction_result_id=None,
                organisation_id=job.organisation_id,
                document_id=document.id,
                finding_code=f.finding_code,
                severity=f.severity,
                description=f.description,
                related_evidence_ids=[],
                related_property_ids=[],
                blocks_downstream_use=f.blocks_downstream_use,
            )
            self._session.add(finding)
            self._session.flush()

            self._add_event(
                job,
                "QUALITY_GATE_COMPLETED",
                stage="QUALITY_GATE",
                message=f.finding_code,
                metadata={
                    "finding_code": f.finding_code,
                    "severity": f.severity,
                    "description": f.description,
                    "blocks_downstream_use": f.blocks_downstream_use,
                },
            )

        return outcome, findings

    # ------------------------------------------------------------------ persistence

    def _persist_extraction(
        self,
        job: IngestionJob,
        document: IndustrialDocument,
        package: ExtractionPackage,
        outcome: str,
        findings: list[QualityFinding],
    ) -> ExtractionResult:
        result = ExtractionResult(
            id=uuid4(),
            organisation_id=job.organisation_id,
            document_id=document.id,
            job_id=job.id,
            extractor_version=package.extractor_version,
            extraction_version=package.extractor_version,
            status=(
                ExtractionStatus.EXTRACTED
                if outcome == QualityFindingOutcome.PASS
                else ExtractionStatus.AMBIGUOUS
                if outcome == QualityFindingOutcome.PASS_WITH_WARNINGS
                else ExtractionStatus.UNVERIFIED
                if outcome == QualityFindingOutcome.NEEDS_REVIEW
                else ExtractionStatus.REJECTED
            ),
            summary={
                "page_count": len(package.pages),
                "table_count": len(package.tables),
                "material_count": len(package.materials),
                "measurement_count": len(package.measurements),
                "has_scanned_pages": package.has_scanned_pages,
                "ocr_available": package.ocr_available,
                "quality_outcome": outcome,
            },
            error_information={"errors": package.errors} if package.errors else None,
            started_at=job.started_at,
            completed_at=datetime.now(UTC),
            duration_ms=job.duration_ms,
        )
        self._session.add(result)
        self._session.flush()

        evidence_map: dict[str, UUID] = {}
        for measurement in package.measurements:
            evidence_id = uuid4()
            evidence_type = (
                EvidenceType.TABLE_CELL
                if measurement.table_identifier
                else EvidenceType.TEXT
            )
            evidence = EvidenceRecord(
                id=evidence_id,
                organisation_id=job.organisation_id,
                document_id=document.id,
                extraction_result_id=result.id,
                evidence_type=evidence_type,
                page_number=measurement.page_number,
                source_text=measurement.source_text,
                normalized_text=measurement.source_text,
                extraction_method=("table" if measurement.table_identifier else "text"),
                extraction_confidence=measurement.confidence,
            )
            self._session.add(evidence)
            self._session.flush()
            evidence_map[measurement.source_text] = evidence_id

        material_map: dict[str, UUID] = {}
        for material in package.materials:
            material_id = uuid4()
            material_record = ExtractedMaterial(
                id=material_id,
                organisation_id=job.organisation_id,
                extraction_result_id=result.id,
                material_name=material.name,
                canonical_name=material.canonical_name,
                material_category_candidate=material.category_candidate,
                source_evidence_id=evidence_map.get(material.source_text),
                extraction_status=ExtractionStatus.EXTRACTED,
            )
            self._session.add(material_record)
            self._session.flush()
            material_map[material.name] = material_id

        fallback_material_id: UUID | None = None
        if package.measurements and not material_map:
            fallback_material_id = uuid4()
            fallback = ExtractedMaterial(
                id=fallback_material_id,
                organisation_id=job.organisation_id,
                extraction_result_id=result.id,
                material_name="Unknown material",
                canonical_name=None,
                material_category_candidate=None,
                source_evidence_id=None,
                extraction_status=ExtractionStatus.EXTRACTED,
            )
            self._session.add(fallback)
            self._session.flush()
            material_map["Unknown material"] = fallback_material_id

        for measurement in package.measurements:
            property_id = uuid4()
            material_id = self._find_material_id(
                material_map, measurement, package.materials
            )
            if material_id is None:
                material_id = fallback_material_id
            property_record = ExtractedProperty(
                id=property_id,
                organisation_id=job.organisation_id,
                material_id=material_id,
                property_name=measurement.property_name,
                canonical_property=measurement.canonical_property,
                raw_value=measurement.raw_value,
                numeric_value=measurement.numeric_value,
                raw_unit=measurement.raw_unit,
                canonical_unit=measurement.canonical_unit,
                normalised_value=measurement.normalised_value,
                measurement_basis=measurement.measurement_basis,
                extraction_status=(
                    ExtractionStatus.EXTRACTED
                    if measurement.confidence and measurement.confidence >= 0.6
                    else ExtractionStatus.AMBIGUOUS
                ),
                evidence_id=evidence_map.get(measurement.source_text),
            )
            self._session.add(property_record)

        version = ExtractionVersion(
            id=uuid4(),
            extraction_result_id=result.id,
            organisation_id=job.organisation_id,
            document_id=document.id,
            job_id=job.id,
            pipeline_version="0.1.0",
            extractor_versions={"extractor": package.extractor_version},
            ocr_engine="tesseract" if package.has_scanned_pages else None,
            ocr_engine_version=None,
            config_fingerprint=None,
            triggered_by="system",
            triggered_by_user_id=None,
            creation_timestamp=datetime.now(UTC),
            is_active=True,
            extraction_status=result.status.value,
        )
        self._session.add(version)
        self._session.flush()

        self._session.execute(
            """
            UPDATE extraction_versions
            SET is_active = false
            WHERE document_id = :doc_id AND id != :vid
            """,
            {"doc_id": document.id, "vid": version.id},
        )

        for f in findings:
            f.extraction_result_id = result.id

        self._session.commit()
        self._session.refresh(result)
        return result

    # ------------------------------------------------------------------ failure handling

    def _handle_failure(
        self,
        job: IngestionJob,
        error: ProcessingError,
        started: float,
    ) -> IngestionJob | None:
        document = self._session.get(IndustrialDocument, job.document_id)
        duration_ms = max(0, int((time.perf_counter() - started) * 1000))

        if job.status is not IngestionJobStatus.RUNNING:
            self._session.rollback()
            return self._jobs.get_by_id(job.id)

        retryable = getattr(error, "retryable", False)
        error_classification = "RETRYABLE" if retryable else "PERMANENT"

        validate_job_transition(job.status, IngestionJobStatus.FAILED)
        job.status = IngestionJobStatus.FAILED
        job.current_stage = getattr(error, "stage", "UNKNOWN")
        job.error_code = getattr(error, "code", "processing_error")
        job.error_message = getattr(error, "message", str(error))
        job.completed_at = datetime.now(UTC)
        job.duration_ms = duration_ms
        job.error_classification = error_classification

        if document is not None:
            document.processing_status = ProcessingStatus.FAILED

        self._add_event(
            job,
            "JOB_FAILED",
            stage=getattr(error, "stage", "UNKNOWN"),
            message=getattr(error, "message", str(error)),
            metadata={
                "error_code": getattr(error, "code", "processing_error"),
                "attempt_count": job.attempt_count,
                "retryable": retryable,
                "duration_ms": duration_ms,
                "error_classification": error_classification,
            },
        )
        record_audit_event(
            self._session,
            organisation_id=job.organisation_id,
            actor_user_id=None,
            action="document.extraction_failed",
            entity_type="extraction_result",
            entity_id=job.document_id,
            metadata={
                "job_id": str(job.id),
                "error_code": getattr(error, "code", "processing_error"),
                "attempt_count": job.attempt_count,
                "duration_ms": duration_ms,
            },
        )

        if retryable and job.attempt_count < job.max_attempts:
            job.retry_count += 1
            backoff = min(
                self._base_backoff * (2 ** (job.retry_count - 1)),
                self._max_backoff,
            )
            job.next_retry_at = datetime.now(UTC) + timedelta(seconds=backoff)
            validate_job_transition(job.status, IngestionJobStatus.QUEUED)
            job.status = IngestionJobStatus.QUEUED
            job.current_stage = "QUEUED"
            job.progress_percentage = 0
            job.completed_at = None
            if document is not None:
                document.processing_status = ProcessingStatus.QUEUED

            self._add_event(
                job,
                "RETRY_SCHEDULED",
                stage="RETRY_WAIT",
                message=(
                    f"Retry scheduled in {backoff:.0f}s "
                    f"(attempt {job.retry_count}/{job.max_attempts})."
                ),
                metadata={
                    "error_code": getattr(error, "code", "processing_error"),
                    "retry_count": job.retry_count,
                    "max_attempts": job.max_attempts,
                    "backoff_seconds": backoff,
                    "next_retry_at": job.next_retry_at.isoformat(),
                },
            )
            self._session.commit()
            logger.warning(
                "extraction_job_retry_scheduled",
                extra={
                    "event": "extraction_job_retry_scheduled",
                    "job_id": str(job.id),
                    "retry_count": job.retry_count,
                    "backoff_seconds": backoff,
                },
            )
            return job

        if document is not None:
            record_audit_event(
                self._session,
                organisation_id=job.organisation_id,
                actor_user_id=None,
                action="document.extraction_failed",
                entity_type="extraction_result",
                entity_id=job.document_id,
                metadata={
                    "job_id": str(job.id),
                    "error_code": getattr(error, "code", "processing_error"),
                    "attempt_count": job.attempt_count,
                    "duration_ms": duration_ms,
                },
            )
        self._session.commit()
        logger.warning(
            "extraction_job_failed",
            extra={
                "event": "extraction_job_failed",
                "job_id": str(job.id),
                "error_code": getattr(error, "code", "processing_error"),
                "attempt_count": job.attempt_count,
            },
        )
        return job

    # ------------------------------------------------------------------ cancellation

    def cancel_job(self, actor: User, job_id: UUID) -> IngestionJob | None:
        """Request cancellation of a job."""
        self._require_role(actor)

        job = self._jobs.get_for_organisation(actor.organisation_id, job_id)
        if job is None:
            raise NotFoundError("job_not_found", "Job not found.")

        if job.status in (
            IngestionJobStatus.COMPLETED,
            IngestionJobStatus.CANCELLED,
        ):
            return job

        if job.status in (
            IngestionJobStatus.QUEUED,
            IngestionJobStatus.RUNNING,
            IngestionJobStatus.RETRY_WAIT,
        ):
            validate_job_transition(job.status, IngestionJobStatus.CANCEL_REQUESTED)
            job.status = IngestionJobStatus.CANCEL_REQUESTED
            job.cancellation_requested_at = datetime.now(UTC)
            if job.status is IngestionJobStatus.QUEUED:
                job.status = IngestionJobStatus.CANCELLED
                job.current_stage = "CANCELLED"
                document = self._session.get(IndustrialDocument, job.document_id)
                if document is not None:
                    document.processing_status = ProcessingStatus.CANCELLED
            self._session.commit()

            self._add_event(
                job,
                "CANCEL_REQUESTED",
                stage=job.current_stage or "UNKNOWN",
                message="Cancellation requested.",
            )
            record_audit_event(
                self._session,
                organisation_id=job.organisation_id,
                actor_user_id=actor.id,
                action="document.extraction_cancelled",
                entity_type="extraction_result",
                entity_id=job.document_id,
                metadata={"job_id": str(job.id)},
            )
            return job

        return job

    def retry_job(self, actor: User, job_id: UUID) -> IngestionJob | None:
        """Manually retry a failed or partial job."""
        self._require_role(actor)

        job = self._jobs.get_for_organisation(actor.organisation_id, job_id)
        if job is None:
            raise NotFoundError("job_not_found", "Job not found.")

        if job.status not in (
            IngestionJobStatus.FAILED,
            IngestionJobStatus.PARTIAL,
        ):
            raise ConflictError(
                "job_not_retryable",
                "Only failed or partial jobs can be retried.",
            )

        job.attempt_count = 0
        job.retry_count = 0
        job.error_code = None
        job.error_message = None
        job.completed_at = None
        validate_job_transition(job.status, IngestionJobStatus.QUEUED)
        job.status = IngestionJobStatus.QUEUED
        job.current_stage = "QUEUED"
        job.progress_percentage = 0

        self._add_event(
            job,
            "REPROCESS_REQUESTED",
            stage="QUEUED",
            message="Manual retry requested.",
        )
        self._session.commit()

        return self.run_job(job.id)

    # ------------------------------------------------------------------ stage helpers

    def _advance_job_stage(self, job: IngestionJob, stage: str, progress: int) -> None:
        job.current_stage = stage
        job.progress_percentage = progress
        self._session.commit()

        stage_record = JobStage(
            id=uuid4(),
            job_id=job.id,
            stage_name=stage,
            status=JobStageStatus.RUNNING,
            started_at=datetime.now(UTC),
            attempt_number=job.attempt_count + 1,
        )
        self._session.add(stage_record)
        self._session.commit()

    def _complete_job_stage(self, job: IngestionJob, stage: str) -> None:
        self._session.query(JobStage).filter(
            JobStage.job_id == job.id,
            JobStage.stage_name == stage,
            JobStage.status == JobStageStatus.RUNNING,
        ).update(
            {
                JobStage.status: JobStageStatus.COMPLETED,
                JobStage.completed_at: datetime.now(UTC),
            },
            synchronize_session=False,
        )
        self._session.commit()

    def _find_material_id(
        self,
        material_map: dict[str, UUID],
        measurement,
        materials,
    ) -> UUID | None:
        source_lower = (measurement.source_text or "").lower()
        for material in materials:
            if (
                material.canonical_name
                and material.canonical_name.lower() in source_lower
            ):
                return material_map.get(material.name)
            if material.name.lower() in source_lower:
                return material_map.get(material.name)
        return None

    def _add_event(
        self,
        job: IngestionJob,
        event_type: str,
        *,
        stage: str | None,
        message: str | None,
        metadata: dict[str, object] | None = None,
    ) -> None:
        from app.modules.ingestion.models.event import (
            DocumentProcessingEvent,
            ProcessingEventType,
        )

        try:
            et = ProcessingEventType(event_type)
        except ValueError:
            et = ProcessingEventType.DOCUMENT_PROCESSING_FAILED

        self._events.add(
            DocumentProcessingEvent(
                organisation_id=job.organisation_id,
                document_id=job.document_id,
                job_id=job.id,
                event_type=et.value,
                stage=stage,
                message=message,
                event_metadata=metadata or {},
            )
        )
        self._session.flush()

    def _require_role(self, actor: User) -> None:
        if actor.role not in EXTRACTION_ROLES:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to perform this action.",
            )

    def recover_interrupted_jobs(self, session) -> list[UUID]:
        """Requeue interrupted RUNNING jobs and mark exhausted jobs as failed."""
        jobs = IngestionJobRepository(session)
        documents = IndustrialDocumentRepository(session)

        for job_id in jobs.list_running_job_ids():
            job = jobs.get_for_update(job_id)
            if job is None or job.status is not IngestionJobStatus.RUNNING:
                continue
            document = documents.get_for_organisation(
                job.organisation_id, job.document_id, include_deleted=True
            )
            job.completed_at = datetime.now(UTC)
            validate_job_transition(job.status, IngestionJobStatus.FAILED)
            job.status = IngestionJobStatus.FAILED
            job.error_code = "worker_interrupted"
            job.error_message = (
                "Processing was interrupted when the application restarted."
            )
            job.current_stage = "INTERRUPTED"
            job.duration_ms = None

            self._add_event(
                job,
                "JOB_FAILED",
                stage="INTERRUPTED",
                message=job.error_message,
                metadata={
                    "error_code": "worker_interrupted",
                    "attempt_count": job.attempt_count,
                    "retryable": True,
                },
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
                self._add_event(
                    job,
                    "JOB_CREATED",
                    stage="QUEUED",
                    message="Requeued after interrupted worker.",
                    metadata={"reason": "worker_interrupted"},
                )
            elif document is not None:
                document.processing_status = ProcessingStatus.FAILED

        session.commit()
        return jobs.list_queued_job_ids()
