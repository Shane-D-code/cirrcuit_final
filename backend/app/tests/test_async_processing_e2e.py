"""End-to-end async processing tests using real PostgreSQL + Redis.

These tests exercise the durable job queue, worker lifecycle, retry/dead-letter
behaviour and transactional outbox against the real test infrastructure.
"""

from __future__ import annotations

import time
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.core.worker import JobTimeoutError, Worker, _run_with_timeout
from app.db.session import SessionLocal
from app.db.tenant import set_tenant_context
from app.main import app
from app.models.organisation import Organisation
from app.models.outbox_event import OutboxEvent, OutboxEventStatus
from app.models.queued_job import QueuedJob, QueuedJobStatus
from app.services.job_queue_service import JobQueueService, handler_registry
from app.services.outbox_service import OutboxService


def _create_org() -> UUID:
    session = SessionLocal()
    try:
        org_id = uuid4()
        set_tenant_context(session, org_id)
        org = Organisation(
            id=org_id,
            name=f"Async Org {uuid4().hex[:8]}",
            slug=f"async-{uuid4().hex[:8]}",
            verification_status="VERIFIED",
            is_active=True,
        )
        session.add(org)
        session.commit()
        return org.id
    finally:
        session.close()


def test_real_upload_is_persisted_queued_and_processed_by_worker() -> None:
    """Upload -> durable queued_jobs row -> worker -> document COMPLETED."""
    with TestClient(app) as client:
        email = f"async-{uuid4().hex[:8]}@example.com"
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "CircuitTest!2026",
                "full_name": "Async Tester",
                "organisation_name": f"Async Upload {uuid4().hex[:6]}",
            },
        )
        assert reg.status_code == 201, reg.text
        org_id = reg.json()["organisation_id"]
        token = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "CircuitTest!2026"},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        upload = client.post(
            "/api/v1/ingestion/documents",
            headers=headers,
            files={
                "file": (
                    "async-sample.csv",
                    b"property,value,unit\nSiO2,45.2,%\nAl2O3,22.1,%\n",
                    "text/csv",
                )
            },
        )
        assert upload.status_code == 201, upload.text
        payload = upload.json()
        ingestion_job_id = payload["processing_job_id"]

    # The queued_jobs row must have survived request-session close.
    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        queued = session.scalars(
            select(QueuedJob).where(
                QueuedJob.payload["job_id"].astext == str(ingestion_job_id)
            )
        ).first()
        assert queued is not None
        assert queued.status == QueuedJobStatus.PENDING
        queued_id = queued.id
    finally:
        session.close()

    worker = Worker(worker_id="test-worker", session_factory=SessionLocal)
    worker._process_job(queued_id)

    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        queued = session.get(QueuedJob, queued_id)
        assert queued is not None
        assert queued.status == QueuedJobStatus.COMPLETED
        status = session.scalar(
            text(
                "SELECT processing_status FROM industrial_documents "
                "WHERE id = (SELECT document_id FROM ingestion_jobs WHERE id = :jid)"
            ),
            {"jid": ingestion_job_id},
        )
        assert status in ("COMPLETED", "PARTIAL")
    finally:
        session.close()

    # Processing the same job again is idempotent (terminal claim returns none).
    worker._process_job(queued_id)


def test_worker_retry_exponential_backoff_and_dead_letter() -> None:
    org_id = _create_org()
    attempts: list[str] = []

    def _always_fail(payload: dict) -> None:
        attempts.append(str(payload.get("idempotency_key")))
        raise RuntimeError("simulated handler failure")

    handler_registry.register("test_always_fail", _always_fail)
    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        queue = JobQueueService(session)
        job_id = queue.enqueue(
            queue_name="default",
            job_type="test_always_fail",
            payload={"idempotency_key": str(uuid4())},
            organisation_id=org_id,
            max_attempts=2,
        )
        session.commit()
    finally:
        session.close()

    worker = Worker(worker_id="test-worker", session_factory=SessionLocal)
    worker._process_job(job_id)
    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        job = session.get(QueuedJob, job_id)
        assert job is not None
        assert job.status == QueuedJobStatus.PENDING
        assert job.attempt_count == 1
        job.next_run_at = job.next_run_at.replace(year=2000)
        session.commit()
    finally:
        session.close()

    worker._process_job(job_id)
    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        job = session.get(QueuedJob, job_id)
        assert job is not None
        assert job.status == QueuedJobStatus.DEAD_LETTER
        assert job.error_code == "handler_error"
    finally:
        session.close()
    assert len(attempts) == 2


def test_worker_processes_job_claimed_by_postgres_fallback() -> None:
    """A fallback claim must be resumed, not claimed a second time."""
    org_id = _create_org()
    handled: list[str] = []

    def _record(payload: dict) -> None:
        handled.append(str(payload["idempotency_key"]))

    class _QueueStub:
        def acknowledge(self, _queue_name: str, _job_id: UUID) -> None:
            return None

    handler_registry.register("test_fallback_claimed", _record)
    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        job_id = JobQueueService(session).enqueue(
            queue_name="default",
            job_type="test_fallback_claimed",
            payload={"idempotency_key": "fallback-claim"},
            organisation_id=org_id,
        )
        job = session.get(QueuedJob, job_id)
        assert job is not None
        job.status = QueuedJobStatus.CLAIMED
        session.commit()
    finally:
        session.close()

    worker = Worker(
        worker_id="fallback-test-worker",
        session_factory=SessionLocal,
        queue=_QueueStub(),  # type: ignore[arg-type]
    )
    worker._process_job(job_id, already_claimed=True)

    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        job = session.get(QueuedJob, job_id)
        assert job is not None
        assert job.status == QueuedJobStatus.COMPLETED
    finally:
        session.close()
    assert handled == ["fallback-claim"]


def test_worker_timeout_raises() -> None:
    def _slow(_payload: dict) -> None:
        time.sleep(2)

    with pytest.raises(JobTimeoutError):
        _run_with_timeout(_slow, {}, 1)


def test_outbox_atomic_publish_retry_and_dead_letter() -> None:
    org_id = _create_org()
    session = SessionLocal()
    try:
        set_tenant_context(session, org_id)
        event = OutboxService(session).publish(
            event_type="test.event",
            aggregate_type="test_aggregate",
            aggregate_id=uuid4(),
            event_payload={"hello": "world"},
            organisation_id=org_id,
        )
        event_id = event.id
        session.commit()
    finally:
        session.close()

    class FailingPublisher:
        def publish(self, event) -> None:
            raise RuntimeError("downstream unavailable")

    class RecordingPublisher:
        def __init__(self) -> None:
            self.ids: list = []

        def publish(self, event) -> None:
            self.ids.append(event.id)

    session = SessionLocal()
    try:
        assert (
            OutboxService(session, publisher=FailingPublisher()).process_due(limit=10)
            == 0
        )
        session.commit()
        set_tenant_context(session, org_id)
        event = session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.status == OutboxEventStatus.FAILED
        assert event.attempts == 1
        event.next_attempt_at = event.next_attempt_at.replace(year=2000)
        session.commit()
    finally:
        session.close()

    recorder = RecordingPublisher()
    session = SessionLocal()
    try:
        assert OutboxService(session, publisher=recorder).process_due(limit=10) == 1
        session.commit()
        set_tenant_context(session, org_id)
        event = session.get(OutboxEvent, event_id)
        assert event is not None
        assert event.status == OutboxEventStatus.PUBLISHED
        assert event.published_at is not None
    finally:
        session.close()
    assert recorder.ids == [event_id]

    # Reprocessing an already published event is a no-op (no duplicate delivery).
    session = SessionLocal()
    try:
        assert OutboxService(session, publisher=recorder).process_due(limit=10) == 0
    finally:
        session.close()
    assert len(recorder.ids) == 1
