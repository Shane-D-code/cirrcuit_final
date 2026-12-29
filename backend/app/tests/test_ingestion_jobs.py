import io
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select, text

from app.core.security import hash_password
from app.db.tenant import set_tenant_context
from app.db.session import SessionLocal
from app.models.organisation import Organisation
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
    ALLOWED_JOB_TRANSITIONS,
    IngestionJob,
    IngestionJobStatus,
    InvalidJobTransitionError,
    validate_job_transition,
)
from app.modules.ingestion.repositories.event_repository import (
    DocumentProcessingEventRepository,
)
from app.modules.ingestion.storage import get_document_storage
from app.modules.ingestion.workers.runner import (
    IngestionJobRunner,
    recover_interrupted_jobs,
)


def _new_session():
    return SessionLocal()


def _create_organisation(session, name="Job Foundry") -> Organisation:
    org_id = uuid4()
    set_tenant_context(session, org_id)
    organisation = Organisation(
        id=org_id,
        name=name,
        slug=f"job-foundry-{uuid4().hex[:6]}",
        industry_type="Manufacturing",
        country="GB",
    )
    session.add(organisation)
    session.flush()
    return organisation


def _create_user(session, organisation, role=UserRole.ADMIN) -> User:
    set_tenant_context(session, organisation.id)
    user = User(
        email=f"job-{uuid4().hex[:6]}@example.com",
        full_name="Job Runner",
        password_hash=hash_password("JobSecret!2026"),
        organisation_id=organisation.id,
        role=role,
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    session.flush()
    return user


def _create_document(
    session,
    organisation,
    user,
    original_filename="report.pdf",
    status=DocumentStatus.ACTIVE,
    processing_status=ProcessingStatus.UPLOADED,
) -> IndustrialDocument:
    set_tenant_context(session, organisation.id)
    document = IndustrialDocument(
        id=uuid4(),
        organisation_id=organisation.id,
        uploaded_by=user.id,
        original_filename=original_filename,
        storage_key=f"{uuid4()}/{uuid4()}/original",
        mime_type="application/pdf",
        detected_format=DocumentFormat.PDF,
        file_extension=".pdf",
        file_size_bytes=100,
        sha256_checksum=uuid4().hex * 2,
        status=status,
        processing_status=processing_status,
    )
    session.add(document)
    session.flush()
    return document


def _create_job(
    session,
    organisation,
    document,
    status=IngestionJobStatus.QUEUED,
    attempt_count=0,
    max_attempts=3,
) -> IngestionJob:
    set_tenant_context(session, organisation.id)
    job = IngestionJob(
        id=uuid4(),
        organisation_id=organisation.id,
        document_id=document.id,
        status=status,
        progress_percentage=0,
        attempt_count=attempt_count,
        max_attempts=max_attempts,
    )
    session.add(job)
    session.flush()
    return job


def _stored_pdf_document(session, organisation, user) -> IndustrialDocument:
    set_tenant_context(session, organisation.id)
    storage = get_document_storage()
    document_id = uuid4()
    content = b"%PDF-1.4\n%%EOF\n"
    storage.save(
        io.BytesIO(content),
        organisation_id=organisation.id,
        document_id=document_id,
        max_bytes=1024 * 1024,
    )
    import hashlib

    document = IndustrialDocument(
        id=document_id,
        organisation_id=organisation.id,
        uploaded_by=user.id,
        original_filename="report.pdf",
        storage_key=storage.build_storage_key(organisation.id, document_id),
        mime_type="application/pdf",
        detected_format=DocumentFormat.PDF,
        file_extension=".pdf",
        file_size_bytes=len(content),
        sha256_checksum=hashlib.sha256(content).hexdigest(),
        status=DocumentStatus.ACTIVE,
        processing_status=ProcessingStatus.UPLOADED,
    )
    session.add(document)
    session.flush()
    return document


class _FailingStorage:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def build_storage_key(self, organisation_id, document_id) -> str:
        return f"{organisation_id}/{document_id}/original"

    def save(self, stream, *, organisation_id, document_id, max_bytes, chunk_size=None):
        raise self.error

    def open(self, storage_key):
        raise self.error

    def delete(self, storage_key, *, purge=False) -> None:
        raise self.error

    def exists(self, storage_key: str) -> bool:
        raise self.error

    def get_metadata(self, storage_key: str):
        raise self.error

    def purge_document(self, organisation_id, document_id) -> bool:
        raise self.error

    @property
    def root_path(self):
        from pathlib import Path

        return Path("/tmp")


def test_allowed_job_transitions() -> None:
    assert (
        IngestionJobStatus.RUNNING in ALLOWED_JOB_TRANSITIONS[IngestionJobStatus.QUEUED]
    )
    assert not ALLOWED_JOB_TRANSITIONS[IngestionJobStatus.COMPLETED]
    validate_job_transition(IngestionJobStatus.QUEUED, IngestionJobStatus.RUNNING)
    validate_job_transition(IngestionJobStatus.RUNNING, IngestionJobStatus.COMPLETED)
    validate_job_transition(IngestionJobStatus.FAILED, IngestionJobStatus.QUEUED)

    for source in (
        IngestionJobStatus.COMPLETED,
        IngestionJobStatus.PARTIAL,
        IngestionJobStatus.CANCELLED,
    ):
        with pytest.raises(InvalidJobTransitionError):
            validate_job_transition(source, IngestionJobStatus.RUNNING)
    with pytest.raises(InvalidJobTransitionError):
        validate_job_transition(IngestionJobStatus.COMPLETED, IngestionJobStatus.FAILED)


def test_successful_job_completes_and_records_events() -> None:
    session = _new_session()
    try:
        organisation = _create_organisation(session)
        user = _create_user(session, organisation)
        document = _stored_pdf_document(session, organisation, user)
        job = _create_job(session, organisation, document)
        job_id = job.id
        session.commit()

        runner = IngestionJobRunner(session, get_document_storage())
        result = runner.run_job(job_id)

        assert result.status is IngestionJobStatus.COMPLETED
        assert result.progress_percentage == 100
        assert result.duration_ms is not None and result.duration_ms >= 0
        assert result.attempt_count == 1

        refreshed_document = session.get(IndustrialDocument, document.id)
        assert refreshed_document.processing_status is ProcessingStatus.COMPLETED

        events = list(session.scalars(select(DocumentProcessingEvent)).all())
        event_types = {event.event_type for event in events}
        assert ProcessingEventType.DOCUMENT_PROCESSING_STARTED.value in event_types
        assert ProcessingEventType.DOCUMENT_PROCESSING_COMPLETED.value in event_types

        # Running the job again must not re-execute it.
        again = runner.run_job(job_id)
        assert again.status is IngestionJobStatus.COMPLETED
        assert again.attempt_count == 1
    finally:
        session.close()


def test_missing_document_fails_job_safely() -> None:
    session = _new_session()
    try:
        organisation = _create_organisation(session, name="Owner Org")
        _create_user(session, organisation)
        other_organisation = _create_organisation(session, name="Other Org")
        other_user = _create_user(session, other_organisation)
        document = _create_document(session, other_organisation, other_user)
        job = _create_job(session, organisation, document)
        job_id = job.id
        session.commit()
        # Simulate a fresh worker session: drop identity-map objects loaded from
        # the other tenant so RLS hides its document as it would in production.
        session.expunge_all()

        runner = IngestionJobRunner(session, get_document_storage())
        result = runner.run_job(job_id)

        assert result.status is IngestionJobStatus.FAILED
        assert result.error_code == "document_not_found"
        assert result.error_message
        assert "Traceback" not in (result.error_message or "")
        assert result.duration_ms is not None

        job_row = session.get(IngestionJob, job_id)
        assert job_row.status is IngestionJobStatus.FAILED
        assert job_row.error_code == "document_not_found"
    finally:
        session.close()


def test_retryable_failures_are_bounded_and_do_not_loop_forever() -> None:
    session = _new_session()
    try:
        organisation = _create_organisation(session)
        user = _create_user(session, organisation)
        document = _create_document(session, organisation, user)
        job = _create_job(session, organisation, document, max_attempts=2)
        session.commit()

        runner = IngestionJobRunner(
            session,
            _FailingStorage(OSError("storage temporarily unavailable")),
        )

        # The runner executes bounded retries synchronously, so a single call
        # exhausts the retry limit and returns the terminal FAILED state.
        result = runner.run_job(job.id)
        assert result.status is IngestionJobStatus.FAILED
        assert result.attempt_count == 2
        assert result.error_code == "storage_io_error"

        # A further call does not re-execute a terminal job.
        again = runner.run_job(job.id)
        assert again.status is IngestionJobStatus.FAILED
        assert again.attempt_count == 2
    finally:
        session.close()


def test_interrupted_jobs_are_recovered_on_restart() -> None:
    session = _new_session()
    try:
        organisation = _create_organisation(session)
        user = _create_user(session, organisation)
        _create_document(session, organisation, user)
        running_document = _create_document(
            session, organisation, user, original_filename="running.pdf"
        )
        running_job = _create_job(
            session, organisation, running_document, status=IngestionJobStatus.RUNNING
        )
        running_job.attempt_count = 1
        exhausted_document = _create_document(
            session, organisation, user, original_filename="exhausted.pdf"
        )
        exhausted_job = _create_job(
            session, organisation, exhausted_document, status=IngestionJobStatus.RUNNING
        )
        exhausted_job.attempt_count = exhausted_job.max_attempts
        session.commit()

        queued_ids = recover_interrupted_jobs(session)
        # Filter to jobs created in this test (previous tests may have left
        # queued jobs in the shared database).
        test_job_ids = {running_job.id, exhausted_job.id}
        actual_queued = set(queued_ids) & test_job_ids
        assert actual_queued == {running_job.id}

        refreshed_running = session.get(IngestionJob, running_job.id)
        assert refreshed_running.status is IngestionJobStatus.QUEUED
        assert refreshed_running.error_code is None
        assert refreshed_running.document.processing_status is ProcessingStatus.QUEUED

        refreshed_exhausted = session.get(IngestionJob, exhausted_job.id)
        assert refreshed_exhausted.status is IngestionJobStatus.FAILED
        assert refreshed_exhausted.error_code == "worker_interrupted"
        assert refreshed_exhausted.document.processing_status is ProcessingStatus.FAILED

        event_types = {
            event.event_type
            for event in session.scalars(select(DocumentProcessingEvent)).all()
        }
        assert ProcessingEventType.DOCUMENT_PROCESSING_FAILED.value in event_types
        assert ProcessingEventType.DOCUMENT_QUEUED.value in event_types
    finally:
        session.close()


def test_event_history_is_chronological_and_scoped() -> None:
    session = _new_session()
    try:
        organisation = _create_organisation(session)
        user = _create_user(session, organisation)
        document = _create_document(session, organisation, user)
        job = _create_job(session, organisation, document)
        session.commit()

        now = datetime.now(UTC)
        older = DocumentProcessingEvent(
            organisation_id=organisation.id,
            document_id=document.id,
            job_id=job.id,
            event_type=ProcessingEventType.DOCUMENT_UPLOADED.value,
            stage="UPLOADED",
            message="older",
            event_metadata={},
            created_at=now - timedelta(hours=1),
        )
        newer = DocumentProcessingEvent(
            organisation_id=organisation.id,
            document_id=document.id,
            job_id=job.id,
            event_type=ProcessingEventType.DOCUMENT_VALIDATED.value,
            stage="VALIDATED",
            message="newer",
            event_metadata={},
            created_at=now,
        )
        session.add_all([older, newer])
        session.commit()

        repository = DocumentProcessingEventRepository(session)
        events = repository.list_for_document(organisation.id, document.id)
        assert [event.id for event in events] == [older.id, newer.id]
    finally:
        session.close()
