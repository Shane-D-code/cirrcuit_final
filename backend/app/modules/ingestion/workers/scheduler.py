from __future__ import annotations

import logging
import threading
from uuid import UUID

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.modules.ingestion.extractors.router import ExtractorRouter
from app.modules.ingestion.services.extraction_service import ExtractionService
from app.modules.ingestion.storage import get_document_storage
from app.modules.ingestion.workers.runner import (
    IngestionJobRunner,
    recover_interrupted_jobs,
)

logger = logging.getLogger("circuit.ingestion.scheduler")


def run_ingestion_job_with_session(session: Session, job_id: UUID) -> None:
    storage = get_document_storage()
    extraction_service = ExtractionService(
        session, storage=storage, router=ExtractorRouter()
    )
    runner = IngestionJobRunner(
        session, storage=storage, extraction_service=extraction_service
    )
    runner.run_job(job_id)


def run_ingestion_job(job_id: UUID) -> None:
    """In-process background entry point. A dedicated worker can call the runner instead."""

    session = SessionLocal()
    try:
        run_ingestion_job_with_session(session, job_id)
    except Exception:
        session.rollback()
        logger.exception(
            "ingestion_background_task_failed",
            extra={"event": "ingestion_background_task_failed", "job_id": str(job_id)},
        )
    finally:
        session.close()


class BackgroundJobScheduler:
    """Schedules persisted jobs with FastAPI's in-process background task runner.

    Job creation is committed before this scheduler is called. The interface is deliberately
    narrow so a Redis/Celery or queue worker can replace it without changing the service.
    """

    def schedule(self, background_tasks: BackgroundTasks, job_id: UUID) -> None:
        if not get_settings().ingestion_auto_process:
            return
        background_tasks.add_task(run_ingestion_job, job_id)


def recover_and_dispatch_jobs() -> list[UUID]:
    """Recover interrupted jobs at startup and dispatch queued jobs in daemon threads."""

    settings = get_settings()
    if not settings.ingestion_auto_process:
        return []
    session = SessionLocal()
    try:
        queued_ids = recover_interrupted_jobs(session)
    except Exception:
        session.rollback()
        logger.exception(
            "ingestion_recovery_failed", extra={"event": "ingestion_recovery_failed"}
        )
        return []
    finally:
        session.close()

    for job_id in queued_ids:
        thread = threading.Thread(
            target=run_ingestion_job,
            args=(job_id,),
            name=f"ingestion-{job_id}",
            daemon=True,
        )
        thread.start()
    if queued_ids:
        logger.info(
            "ingestion_jobs_recovered",
            extra={
                "event": "ingestion_jobs_recovered",
                "queued_job_ids": [str(job_id) for job_id in queued_ids],
            },
        )
    return queued_ids
