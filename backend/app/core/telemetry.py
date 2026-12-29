"""OpenTelemetry instrumentation (Module F — Observability).

Wires the FastAPI application into OpenTelemetry when ``OTEL_ENABLED=true``.
Traces are exported via OTLP to ``OTEL_EXPORTER_OTLP_ENDPOINT`` (e.g. a
Collector running as a sidecar). When disabled, this module is a no-op so the
application starts without any observability dependencies.

Only safe attributes are ever recorded: route, status code, duration, request
ID, organisation ID (derived from the authenticated user, never a raw token) and
query parameters that do not contain secrets. Passwords, refresh tokens,
authorization headers and laboratory report content are never emitted as span
attributes or log fields.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("circuit.telemetry")

_tracer_provider_installed = False


def is_enabled() -> bool:
    from app.core.config import get_settings

    return bool(get_settings().otel_enabled)


def instrument_app(app: FastAPI) -> None:
    """Attach OpenTelemetry tracing and request metrics middleware.

    Safe to call multiple times; subsequent calls are no-ops.
    """
    global _tracer_provider_installed
    if not is_enabled():
        return
    if _tracer_provider_installed:
        return
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        from app.core.config import get_settings

        settings = get_settings()
        resource = Resource.create(
            {
                "service.name": settings.otel_service_name,
                "service.version": settings.version,
                "deployment.environment": settings.app_env,
            }
        )
        provider = TracerProvider(resource=resource)
        exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)

        FastAPIInstrumentor.instrument_app(app)
        SQLAlchemyInstrumentor().instrument()

        _tracer_provider_installed = True
        logger.info(
            "opentelemetry_enabled",
            extra={
                "event": "opentelemetry_enabled",
                "service": settings.otel_service_name,
                "environment": settings.app_env,
            },
        )
    except ImportError as exc:
        # OpenTelemetry dependencies are optional; degrade gracefully in
        # environments where they are not installed.
        logger.warning(
            "opentelemetry_disabled_missing_deps",
            extra={
                "event": "opentelemetry_disabled_missing_deps",
                "detail": str(exc),
            },
        )


class TelemetryMiddleware(BaseHTTPMiddleware):
    """Lightweight request telemetry that does not depend on the OTEL SDK.

    Records request duration and status in structured logs (already emitted by
    RequestContextMiddleware) and attaches organisation context when the
    request is authenticated. This keeps the hot path dependency-free while
    still producing observability data in every environment.
    """

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        from app.core.logging import request_id_context

        started = (
            request.state.request_id if hasattr(request.state, "request_id") else None
        )
        response = await call_next(request)
        organisation_id = getattr(request.state, "organisation_id", None)
        fields: dict[str, Any] = {
            "event": "request_telemetry",
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "request_id": request_id_context.get(),
        }
        if organisation_id is not None:
            fields["organisation_id"] = str(organisation_id)
        if started is not None:
            fields["request_id"] = started
        logger.info("request_telemetry", extra=fields)
        return response
