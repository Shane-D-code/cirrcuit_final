import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DbSession
from app.core.config import Settings, get_settings
from app.core.queue import QueueClient
from app.schemas.health import HealthResponse, ReadinessChecks, ReadinessResponse

logger = logging.getLogger("circuit.health")

router = APIRouter(tags=["health"])

SettingsDep = Annotated[Settings, Depends(get_settings)]


def _queue_health() -> tuple[dict[str, int], list[str]]:
    """Return per-queue depth and active worker ids (degraded if Redis is down)."""
    try:
        queue = QueueClient()
        depths = {name: queue.queue_depth(name) for name in ("default", "ingestion")}
        workers = queue.active_workers()
        queue.close()
        return depths, workers
    except Exception:  # pragma: no cover - Redis degraded
        logger.exception("queue_health_failed", extra={"event": "queue_health_failed"})
        return {}, []


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness check",
)
def health_check(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        service=settings.app_name,
        version=settings.version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Readiness check",
    responses={
        503: {
            "model": ReadinessResponse,
            "description": "A required dependency is unavailable",
        }
    },
)
def readiness_check(
    response: Response,
    session: DbSession,
    settings: SettingsDep,
) -> ReadinessResponse:
    try:
        session.execute(text("SELECT 1"))
        postgis_version = session.scalar(
            text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")
        )
    except SQLAlchemyError:
        logger.exception(
            "readiness_check_failed", extra={"event": "readiness_check_failed"}
        )
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            service=settings.app_name,
            version=settings.version,
            checks=ReadinessChecks(
                database="unavailable",
                postgis="unknown",
                postgis_version=None,
            ),
            timestamp=datetime.now(UTC),
        )

    queue_depth, active_workers = _queue_health()

    if postgis_version is None:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            service=settings.app_name,
            version=settings.version,
            checks=ReadinessChecks(
                database="ok",
                postgis="missing",
                postgis_version=None,
                queue_depth=queue_depth,
                active_workers=active_workers,
            ),
            timestamp=datetime.now(UTC),
        )

    return ReadinessResponse(
        status="ok",
        service=settings.app_name,
        version=settings.version,
        checks=ReadinessChecks(
            database="ok",
            postgis="enabled",
            postgis_version=str(postgis_version),
            queue_depth=queue_depth,
            active_workers=active_workers,
        ),
        timestamp=datetime.now(UTC),
    )
