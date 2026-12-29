import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.csrf import CsrfMiddleware
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.core.telemetry import instrument_app

logger = logging.getLogger("circuit.app")

OPENAPI_DESCRIPTION = """
CIRCUIT is an industrial symbiosis intelligence and orchestration platform.
This API provides the Batch 01 foundation: authentication, organisation-scoped
identity, audit events and service health. Scientific material intelligence and
optimisation modules are introduced in later batches.
""".strip()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging("DEBUG" if settings.debug else "INFO")
    instrument_app(_app)
    logger.info(
        "application_started",
        extra={
            "event": "application_started",
            "environment": settings.app_env,
            "version": settings.version,
        },
    )
    # Background jobs are processed by independent worker processes (see
    # backend/worker.py), not by the application process. Schema migrations are
    # run by a separate deployment step (Module D), never here.
    yield
    logger.info("application_stopped", extra={"event": "application_stopped"})


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging("DEBUG" if settings.debug else "INFO")

    application = FastAPI(
        title=f"{settings.app_name} API",
        version=settings.version,
        description=OPENAPI_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        lifespan=lifespan,
    )

    # add_middleware inserts at the front of the stack, so CORS is added last to remain
    # the outermost layer and attach headers even to errors produced by inner middleware.
    application.add_middleware(
        RequestContextMiddleware,
        hsts=settings.app_env == "production",
        csp=settings.app_env == "production",
    )
    application.add_middleware(
        CsrfMiddleware,
        enabled=settings.csrf_enabled,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-CSRF-Token"],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )

    register_exception_handlers(application)
    application.include_router(api_router, prefix=settings.api_prefix)

    @application.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.version,
            "docs": "/docs",
            "openapi": f"{settings.api_prefix}/openapi.json",
        }

    return application


app = create_app()
