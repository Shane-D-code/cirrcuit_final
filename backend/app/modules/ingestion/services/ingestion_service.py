from __future__ import annotations

import hashlib
import logging
import math
import os
import shutil
import tempfile
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, ConflictError, ForbiddenError, NotFoundError
from app.core.malware_scan import (
    ClamAVScanner,
    MalwareScanner,
    MalwareScannerUnavailable,
    ScanResult,
)
from app.models.malware_scan import MalwareScanRecord
from app.models.user import User, UserRole
from app.modules.ingestion.models.document import (
    DocumentFormat,
    DocumentStatus,
    IndustrialDocument,
    ProcessingStatus,
)
from app.modules.ingestion.models.event import (
    DocumentProcessingEvent,
    ProcessingEventType,
)
from app.modules.ingestion.models.job import (
    IngestionJob,
    IngestionJobStatus,
    IngestionJobType,
)
from app.modules.ingestion.repositories import (
    DocumentProcessingEventRepository,
    IndustrialDocumentRepository,
    IngestionJobRepository,
)
from app.modules.ingestion.schemas.document import (
    IngestionDocumentList,
    IngestionDocumentRead,
    IngestionDocumentUpdate,
)
from app.modules.ingestion.schemas.event import ProcessingEventRead
from app.modules.ingestion.schemas.job import IngestionJobList, IngestionJobRead
from app.modules.ingestion.storage import (
    DocumentStorage,
    StorageObjectNotFound,
    get_document_storage,
)
from app.modules.ingestion.validators import (
    FileValidationLimits,
    ValidatedFile,
    ValidationFailure,
    detect_format_from_filename,
    sanitize_filename,
    validate_file,
)
from app.services.audit_service import record_audit_event

logger = logging.getLogger("circuit.ingestion.service")

UPLOAD_ROLES = frozenset({UserRole.ADMIN, UserRole.ANALYST, UserRole.OPERATOR})
MANAGE_ROLES = frozenset({UserRole.ADMIN, UserRole.OPERATOR, UserRole.ANALYST})


@dataclass(slots=True)
class UploadResult:
    document: IndustrialDocument
    job: IngestionJob


class IngestionService:
    def __init__(
        self,
        session: Session,
        storage: DocumentStorage | None = None,
        scanner: MalwareScanner | None = None,
    ) -> None:
        self._session = session
        self._storage = storage or get_document_storage()
        self._scanner = scanner
        self._documents = IndustrialDocumentRepository(session)
        self._jobs = IngestionJobRepository(session)
        self._events = DocumentProcessingEventRepository(session)

    # ------------------------------------------------------------------ helpers
    def _require_role(self, actor: User, roles: frozenset[UserRole]) -> None:
        if actor.role not in roles:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to perform this action.",
            )

    def _map_validation_failure(self, failure: ValidationFailure) -> AppError:
        return AppError(
            status_code=failure.status_code,
            code=failure.code,
            message=failure.message,
        )

    @staticmethod
    def _add_event(
        session: Session,
        *,
        organisation_id: uuid.UUID,
        document_id: uuid.UUID,
        job_id: uuid.UUID | None,
        event_type: ProcessingEventType,
        stage: str | None,
        message: str | None,
        metadata: dict[str, object] | None = None,
    ) -> DocumentProcessingEvent:
        event = DocumentProcessingEvent(
            organisation_id=organisation_id,
            document_id=document_id,
            job_id=job_id,
            event_type=event_type.value,
            stage=stage,
            message=message,
            event_metadata=metadata or {},
        )
        session.add(event)
        session.flush()
        return event

    def _stream_to_temp(
        self, upload: UploadFile, *, max_bytes: int, chunk_size: int
    ) -> tuple[Path, int, str]:
        temp_path: Path | None = None
        digest = hashlib.sha256()
        size = 0
        try:
            with tempfile.NamedTemporaryFile(
                prefix="circuit-upload-", suffix=".tmp", delete=False
            ) as temp:
                temp_path = Path(temp.name)
                while True:
                    chunk = upload.file.read(chunk_size)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > max_bytes:
                        raise ValidationFailure(
                            "file_too_large",
                            "The uploaded file exceeds the maximum allowed size.",
                            status_code=413,
                        )
                    digest.update(chunk)
                    temp.write(chunk)
                temp.flush()
        except BaseException:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            raise
        if size == 0:
            assert temp_path is not None
            temp_path.unlink(missing_ok=True)
            raise ValidationFailure("empty_file", "The uploaded file is empty.")
        assert temp_path is not None
        return temp_path, size, digest.hexdigest()

    def _quarantine_file(
        self,
        source: Path,
        *,
        organisation_id: uuid.UUID,
        scan_id: uuid.UUID,
        filename: str,
    ) -> str:
        """Copy an infected upload into the isolated quarantine area (0600)."""
        storage_root = get_settings().document_storage_path.resolve()
        quarantine_dir = (
            storage_root / "quarantine" / str(organisation_id) / str(scan_id)
        )
        quarantine_dir.mkdir(parents=True, exist_ok=True)
        target = quarantine_dir / "original"
        temp = quarantine_dir / f".{scan_id}.tmp"
        try:
            shutil.copyfile(source, temp)
            os.chmod(temp, 0o600)
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)
        return str(target.relative_to(storage_root))

    def _record_scan(
        self,
        *,
        actor: User,
        filename: str,
        checksum: str,
        size_bytes: int,
        result: ScanResult | None,
        status: str,
        document_id: uuid.UUID | None,
        detail: str | None = None,
        quarantine_key: str | None = None,
        record_id: uuid.UUID | None = None,
    ) -> MalwareScanRecord:
        now = datetime.now(UTC)
        record = MalwareScanRecord(
            id=record_id or uuid.uuid4(),
            organisation_id=actor.organisation_id,
            document_id=document_id,
            filename=filename,
            sha256_checksum=checksum,
            size_bytes=size_bytes,
            status=status,
            engine=result.engine if result else "clamav",
            engine_version=result.engine_version if result else None,
            signature=result.signature if result else None,
            detail=detail
            if detail is not None
            else (result.detail if result else None),
            quarantine_key=quarantine_key,
            scanned_at=now,
        )
        self._session.add(record)
        self._session.flush()
        return record

    # ------------------------------------------------------------------ upload
    def upload_document(
        self,
        actor: User,
        upload: UploadFile,
        *,
        document_category: str | None = None,
        description: str | None = None,
        source_reference: str | None = None,
    ) -> UploadResult:
        self._require_role(actor, UPLOAD_ROLES)
        settings = get_settings()
        limits = FileValidationLimits.from_settings()

        temp_path: Path | None = None
        stored_key: str | None = None
        try:
            try:
                safe_filename = sanitize_filename(upload.filename)
                expected_format, _ = detect_format_from_filename(safe_filename)
            except ValidationFailure as exc:
                raise self._map_validation_failure(exc) from exc

            max_bytes = limits.max_bytes_for(expected_format)
            try:
                temp_path, _streamed_size, streamed_checksum = self._stream_to_temp(
                    upload,
                    max_bytes=max_bytes,
                    chunk_size=settings.upload_chunk_size_bytes,
                )
            except ValidationFailure as exc:
                raise self._map_validation_failure(exc) from exc

            try:
                validated: ValidatedFile = validate_file(
                    temp_path,
                    original_filename=safe_filename,
                    declared_mime=upload.content_type,
                    expected_format=expected_format,
                    limits=limits,
                )
            except ValidationFailure as exc:
                raise self._map_validation_failure(exc) from exc

            # Duplicate detection is strictly scoped to the caller's organisation.
            existing = self._documents.find_active_by_checksum(
                actor.organisation_id, streamed_checksum
            )
            if existing is not None:
                record_audit_event(
                    self._session,
                    organisation_id=actor.organisation_id,
                    actor_user_id=actor.id,
                    action="document.duplicate_rejected",
                    entity_type="industrial_document",
                    entity_id=existing.id,
                    metadata={
                        "attempted_filename": validated.original_filename,
                        "sha256_checksum": streamed_checksum,
                        "existing_document_id": str(existing.id),
                    },
                )
                self._session.commit()
                raise ConflictError(
                    "duplicate_document",
                    "This document already exists in your organisation.",
                    details={
                        "document_id": str(existing.id),
                        "filename": existing.original_filename,
                        "processing_status": existing.processing_status.value,
                    },
                )

            document_id = uuid.uuid4()
            clean_scan_record: MalwareScanRecord | None = None

            # Malware scan gate: when enabled (mandatory in production), files
            # must receive an explicit CLEAN verdict before storage/queueing.
            if settings.malware_scan_enabled:
                scanner = self._scanner or ClamAVScanner.from_settings(settings)
                try:
                    scan_result = scanner.scan_with_retries(temp_path)
                except MalwareScannerUnavailable as exc:
                    self._record_scan(
                        actor=actor,
                        filename=validated.original_filename,
                        checksum=streamed_checksum,
                        size_bytes=validated.size_bytes,
                        result=None,
                        status="ERROR",
                        document_id=None,
                        detail=str(exc),
                    )
                    record_audit_event(
                        self._session,
                        organisation_id=actor.organisation_id,
                        actor_user_id=actor.id,
                        action="document.malware_scan_unavailable",
                        entity_type="industrial_document",
                        entity_id=document_id,
                        metadata={
                            "filename": validated.original_filename,
                            "sha256_checksum": streamed_checksum,
                            "error": str(exc),
                        },
                    )
                    self._session.commit()
                    raise AppError(
                        status_code=503,
                        code="malware_scan_unavailable",
                        message=(
                            "The document could not be scanned for malware. "
                            "Please try again later."
                        ),
                    ) from exc

                if scan_result.status == "INFECTED":
                    scan_id = uuid.uuid4()
                    quarantine_key = self._quarantine_file(
                        temp_path,
                        organisation_id=actor.organisation_id,
                        scan_id=scan_id,
                        filename=validated.original_filename,
                    )
                    self._record_scan(
                        actor=actor,
                        filename=validated.original_filename,
                        checksum=streamed_checksum,
                        size_bytes=validated.size_bytes,
                        result=scan_result,
                        status="INFECTED",
                        document_id=None,
                        detail=scan_result.detail,
                        quarantine_key=quarantine_key,
                        record_id=scan_id,
                    )
                    record_audit_event(
                        self._session,
                        organisation_id=actor.organisation_id,
                        actor_user_id=actor.id,
                        action="document.malware_detected",
                        entity_type="industrial_document",
                        entity_id=scan_id,
                        metadata={
                            "filename": validated.original_filename,
                            "sha256_checksum": streamed_checksum,
                            "signature": scan_result.signature,
                            "quarantine_key": quarantine_key,
                        },
                    )
                    self._session.commit()
                    raise AppError(
                        status_code=422,
                        code="malware_detected",
                        message="The uploaded file was rejected by malware scanning.",
                    )

                if scan_result.status != "CLEAN":
                    self._record_scan(
                        actor=actor,
                        filename=validated.original_filename,
                        checksum=streamed_checksum,
                        size_bytes=validated.size_bytes,
                        result=scan_result,
                        status="ERROR",
                        document_id=None,
                        detail=scan_result.detail,
                    )
                    self._session.commit()
                    raise AppError(
                        status_code=503,
                        code="malware_scan_unavailable",
                        message="The document could not be scanned for malware.",
                    )

                clean_scan_record = self._record_scan(
                    actor=actor,
                    filename=validated.original_filename,
                    checksum=streamed_checksum,
                    size_bytes=validated.size_bytes,
                    result=scan_result,
                    status="CLEAN",
                    document_id=None,
                )

            try:
                with open(temp_path, "rb") as stream:
                    stored = self._storage.save(
                        stream,
                        organisation_id=actor.organisation_id,
                        document_id=document_id,
                        max_bytes=max_bytes,
                        chunk_size=settings.upload_chunk_size_bytes,
                    )
            except Exception as exc:
                if isinstance(exc, AppError):
                    raise
                logger.exception(
                    "document_storage_failed",
                    extra={
                        "event": "document_storage_failed",
                        "document_id": str(document_id),
                    },
                )
                raise AppError(
                    status_code=500,
                    code="storage_error",
                    message="The document could not be stored safely.",
                ) from exc

            stored_key = stored.storage_key
            if (
                stored.size_bytes != validated.size_bytes
                or stored.sha256_checksum != streamed_checksum
            ):
                raise AppError(
                    status_code=500,
                    code="storage_verification_failed",
                    message="The stored document failed integrity verification.",
                )

            try:
                document = IndustrialDocument(
                    id=document_id,
                    organisation_id=actor.organisation_id,
                    uploaded_by=actor.id,
                    original_filename=validated.original_filename,
                    storage_key=stored.storage_key,
                    mime_type=validated.mime_type,
                    detected_format=validated.detected_format,
                    file_extension=validated.extension,
                    file_size_bytes=stored.size_bytes,
                    sha256_checksum=stored.sha256_checksum,
                    status=DocumentStatus.ACTIVE,
                    processing_status=ProcessingStatus.UPLOADED,
                    upload_source="web_upload",
                    document_category=(document_category or "").strip() or None,
                    description=(description or "").strip() or None,
                    source_reference=(source_reference or "").strip() or None,
                )
                self._documents.add(document)
                if clean_scan_record is not None:
                    clean_scan_record.document_id = document.id

                self._add_event(
                    self._session,
                    organisation_id=actor.organisation_id,
                    document_id=document.id,
                    job_id=None,
                    event_type=ProcessingEventType.DOCUMENT_UPLOADED,
                    stage="UPLOADED",
                    message="Original document uploaded.",
                    metadata={
                        "filename": document.original_filename,
                        "format": document.detected_format.value,
                        "size_bytes": document.file_size_bytes,
                        "sha256_checksum": document.sha256_checksum,
                    },
                )
                self._add_event(
                    self._session,
                    organisation_id=actor.organisation_id,
                    document_id=document.id,
                    job_id=None,
                    event_type=ProcessingEventType.DOCUMENT_VALIDATED,
                    stage="VALIDATED",
                    message="Document signature, structure and size validated.",
                    metadata={"format": document.detected_format.value},
                )

                job = IngestionJob(
                    organisation_id=actor.organisation_id,
                    document_id=document.id,
                    job_type=IngestionJobType.INGESTION,
                    status=IngestionJobStatus.QUEUED,
                    progress_percentage=0,
                    current_stage="QUEUED",
                    attempt_count=0,
                    max_attempts=settings.ingestion_max_attempts,
                )
                self._jobs.add(job)
                document.processing_status = ProcessingStatus.QUEUED
                self._add_event(
                    self._session,
                    organisation_id=actor.organisation_id,
                    document_id=document.id,
                    job_id=job.id,
                    event_type=ProcessingEventType.DOCUMENT_QUEUED,
                    stage="QUEUED",
                    message="Document queued for ingestion processing.",
                    metadata={"job_id": str(job.id)},
                )
                record_audit_event(
                    self._session,
                    organisation_id=actor.organisation_id,
                    actor_user_id=actor.id,
                    action="document.uploaded",
                    entity_type="industrial_document",
                    entity_id=document.id,
                    metadata={
                        "format": document.detected_format.value,
                        "size_bytes": document.file_size_bytes,
                        "sha256_checksum": document.sha256_checksum,
                        "job_id": str(job.id),
                    },
                )
                self._session.commit()
                self._session.refresh(document)
                self._session.refresh(job)
                logger.info(
                    "document_uploaded",
                    extra={
                        "event": "document_uploaded",
                        "document_id": str(document.id),
                        "job_id": str(job.id),
                        "format": document.detected_format.value,
                        "size_bytes": document.file_size_bytes,
                    },
                )
                return UploadResult(document=document, job=job)
            except IntegrityError as exc:
                self._session.rollback()
                existing = self._documents.find_active_by_checksum(
                    actor.organisation_id, streamed_checksum
                )
                if existing is not None:
                    record_audit_event(
                        self._session,
                        organisation_id=actor.organisation_id,
                        actor_user_id=actor.id,
                        action="document.duplicate_rejected",
                        entity_type="industrial_document",
                        entity_id=existing.id,
                        metadata={
                            "attempted_filename": validated.original_filename,
                            "sha256_checksum": streamed_checksum,
                            "existing_document_id": str(existing.id),
                        },
                    )
                    self._session.commit()
                    raise ConflictError(
                        "duplicate_document",
                        "This document already exists in your organisation.",
                        details={
                            "document_id": str(existing.id),
                            "filename": existing.original_filename,
                            "processing_status": existing.processing_status.value,
                        },
                    ) from exc
                raise ConflictError(
                    "document_upload_conflict",
                    "The document could not be registered because of a conflict.",
                ) from exc
            except Exception:
                self._session.rollback()
                raise
        except BaseException:
            if stored_key is not None:
                try:
                    self._storage.delete(stored_key, purge=True)
                except (OSError, ValueError):
                    logger.warning(
                        "document_storage_compensation_failed",
                        extra={"event": "document_storage_compensation_failed"},
                    )
                stored_key = None
            raise
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    # ------------------------------------------------------------------ reads
    def _to_document_read(
        self,
        document: IndustrialDocument,
        uploaded_by_name: str | None,
        latest_job: IngestionJob | None,
    ) -> IngestionDocumentRead:
        return IngestionDocumentRead.from_model(
            document, uploaded_by_name=uploaded_by_name, latest_job=latest_job
        )

    def list_documents(
        self,
        actor: User,
        *,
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
    ) -> IngestionDocumentList:
        rows, total = self._documents.list_with_uploader(
            organisation_id=actor.organisation_id,
            page=page,
            page_size=page_size,
            search=search,
            file_format=file_format,
            status=status,
            processing_status=processing_status,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        document_ids = [document.id for document, _ in rows]
        latest = self._documents.latest_jobs_for_documents(
            actor.organisation_id, document_ids
        )
        items = [
            self._to_document_read(document, uploader_name, latest.get(document.id))
            for document, uploader_name in rows
        ]
        return IngestionDocumentList(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=math.ceil(total / page_size) if total else 0,
        )

    def get_document(
        self, actor: User, document_id: uuid.UUID
    ) -> IngestionDocumentRead:
        row = self._documents.get_with_uploader(actor.organisation_id, document_id)
        if row is None:
            raise NotFoundError("document_not_found", "Document not found.")
        document, uploader_name = row
        latest = self._documents.latest_jobs_for_documents(
            actor.organisation_id, [document.id]
        ).get(document.id)
        return self._to_document_read(document, uploader_name, latest)

    def open_download(
        self, actor: User, document_id: uuid.UUID
    ) -> tuple[IndustrialDocument, BinaryIO]:
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        try:
            stream = self._storage.open(document.storage_key)
        except StorageObjectNotFound as exc:
            raise NotFoundError(
                "document_file_unavailable",
                "The stored document is not available.",
            ) from exc
        except ValueError as exc:
            raise NotFoundError(
                "document_file_unavailable",
                "The stored document is not available.",
            ) from exc

        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="document.downloaded",
            entity_type="industrial_document",
            entity_id=document.id,
            metadata={"format": document.detected_format.value},
        )
        self._session.commit()
        return document, stream

    # ------------------------------------------------------------------ mutations
    def archive_document(
        self, actor: User, document_id: uuid.UUID
    ) -> IngestionDocumentRead:
        self._require_role(actor, MANAGE_ROLES)
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if document.status is not DocumentStatus.ARCHIVED:
            document.status = DocumentStatus.ARCHIVED
            record_audit_event(
                self._session,
                organisation_id=actor.organisation_id,
                actor_user_id=actor.id,
                action="document.archived",
                entity_type="industrial_document",
                entity_id=document.id,
                metadata={},
            )
            self._session.commit()
            self._session.refresh(document)
        return self.get_document(actor, document_id)

    def update_document(
        self,
        actor: User,
        document_id: uuid.UUID,
        update_data: IngestionDocumentUpdate,
    ) -> IngestionDocumentRead:
        """Update mutable document metadata.

        Only ``document_category``, ``description`` and ``source_reference``
        may be changed. Identity fields are immutable.
        """
        self._require_role(actor, MANAGE_ROLES)
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")

        changed_fields: list[str] = []
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            if hasattr(document, field) and getattr(document, field) != value:
                setattr(document, field, value)
                changed_fields.append(field)

        if changed_fields:
            document.updated_at = datetime.now(UTC)
            record_audit_event(
                self._session,
                organisation_id=actor.organisation_id,
                actor_user_id=actor.id,
                action="document.metadata_updated",
                entity_type="industrial_document",
                entity_id=document.id,
                metadata={"changed_fields": changed_fields},
            )
            self._session.commit()
            self._session.refresh(document)

        return self.get_document(actor, document_id)

    def delete_document(self, actor: User, document_id: uuid.UUID) -> None:
        """Soft-delete the registry record and keep the stored original for retention."""

        self._require_role(actor, MANAGE_ROLES)
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id, include_deleted=True
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if document.status is DocumentStatus.DELETED:
            return
        document.status = DocumentStatus.DELETED
        document.deleted_at = datetime.now(UTC)
        record_audit_event(
            self._session,
            organisation_id=actor.organisation_id,
            actor_user_id=actor.id,
            action="document.deleted",
            entity_type="industrial_document",
            entity_id=document.id,
            metadata={"soft_delete": True},
        )
        self._session.commit()
        logger.info(
            "document_soft_deleted",
            extra={"event": "document_soft_deleted", "document_id": str(document.id)},
        )

    def purge_document(
        self, organisation_id: uuid.UUID, document_id: uuid.UUID
    ) -> bool:
        """Explicit retention operation: remove stored bytes and database records.

        Not exposed through the HTTP API. Callers must first soft-delete the document.
        """

        document = self._documents.get_for_organisation(
            organisation_id, document_id, include_deleted=True
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        if document.status is not DocumentStatus.DELETED:
            raise ConflictError(
                "document_not_deleted",
                "A document must be soft-deleted before it can be physically purged.",
            )
        removed = self._storage.purge_document(organisation_id, document.id)
        record_audit_event(
            self._session,
            organisation_id=organisation_id,
            actor_user_id=None,
            action="document.purged",
            entity_type="industrial_document",
            entity_id=document.id,
            metadata={"storage_removed": removed},
        )
        self._documents.hard_delete(document)
        self._session.commit()
        return removed

    # ------------------------------------------------------------------ jobs and events
    def list_jobs(
        self,
        actor: User,
        *,
        page: int,
        page_size: int,
        document_id: uuid.UUID | None = None,
        status: IngestionJobStatus | None = None,
        job_type: IngestionJobType | None = None,
    ) -> IngestionJobList:
        jobs, total = self._jobs.list_for_organisation(
            organisation_id=actor.organisation_id,
            page=page,
            page_size=page_size,
            document_id=document_id,
            status=status,
            job_type=job_type,
        )
        return IngestionJobList(
            items=[IngestionJobRead.model_validate(job) for job in jobs],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=math.ceil(total / page_size) if total else 0,
        )

    def get_job(self, actor: User, job_id: uuid.UUID) -> IngestionJobRead:
        job = self._jobs.get_for_organisation(actor.organisation_id, job_id)
        if job is None:
            raise NotFoundError("job_not_found", "Processing job not found.")
        return IngestionJobRead.model_validate(job)

    def list_document_jobs(
        self,
        actor: User,
        document_id: uuid.UUID,
        *,
        page: int,
        page_size: int,
        status: IngestionJobStatus | None = None,
    ) -> IngestionJobList:
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        return self.list_jobs(
            actor,
            page=page,
            page_size=page_size,
            document_id=document_id,
            status=status,
        )

    def list_document_events(
        self,
        actor: User,
        document_id: uuid.UUID,
        *,
        limit: int = 200,
        offset: int = 0,
    ) -> list[ProcessingEventRead]:
        document = self._documents.get_for_organisation(
            actor.organisation_id, document_id
        )
        if document is None:
            raise NotFoundError("document_not_found", "Document not found.")
        events = self._events.list_for_document(
            actor.organisation_id, document_id, limit=limit, offset=offset
        )
        return [ProcessingEventRead.from_model(event) for event in events]
