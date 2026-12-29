"""Ingestion job handler for the background worker (Module A).

Registers a handler for the ``ingestion`` job type that runs the existing
``IngestionJobRunner`` against a persisted ingestion job. The handler is
idempotent: re-running a COMPLETED job is a no-op.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.session import SessionLocal
from app.db.tenant import (
    clear_tenant_context,
    get_worker_tenant_org_id,
    set_tenant_context,
)
from app.modules.ingestion.models.job import IngestionJobStatus
from app.modules.ingestion.repositories.job_repository import IngestionJobRepository
from app.modules.ingestion.services.extraction_service import ExtractionService
from app.modules.ingestion.storage import get_document_storage
from app.modules.ingestion.workers.runner import IngestionJobRunner
from app.services.job_queue_service import handler_registry

JOB_TYPE_INGESTION = "ingestion"


def _run_ingestion_job(payload: dict[str, Any]) -> None:
    job_id = payload.get("job_id")
    if job_id is None:
        raise ValueError("ingestion job payload missing job_id")
    try:
        job_uuid = UUID(str(job_id))
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"invalid ingestion job id: {job_id}") from exc

    session = SessionLocal()
    try:
        org_id = payload.get("organisation_id") or get_worker_tenant_org_id()
        if org_id is not None:
            set_tenant_context(session, org_id)
        # Idempotency: skip jobs already in a terminal state.
        jobs = IngestionJobRepository(session)
        job = jobs.get_by_id(job_uuid)
        if job is None:
            return
        if job.status in (
            IngestionJobStatus.COMPLETED,
            IngestionJobStatus.FAILED,
            IngestionJobStatus.CANCELLED,
        ):
            return

        storage = get_document_storage()
        extraction_service = ExtractionService(session)
        runner = IngestionJobRunner(
            session, storage=storage, extraction_service=extraction_service
        )
        runner.run_job(job_uuid)
    finally:
        clear_tenant_context(session)
        session.close()


def register_ingestion_handler() -> None:
    handler_registry.register(JOB_TYPE_INGESTION, _run_ingestion_job)
