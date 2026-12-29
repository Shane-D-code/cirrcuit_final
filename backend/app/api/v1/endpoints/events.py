"""Real-time event stream (SSE) and recent outbox activity endpoints."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from typing import Any

import jwt
import redis.asyncio as aioredis
from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.dependencies import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError
from app.core.realtime import channel_for_organisation
from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.db.tenant import clear_tenant_context, set_tenant_context
from app.models.outbox_event import OutboxEvent
from app.models.user import User

logger = logging.getLogger("circuit.api.events")

router = APIRouter(prefix="/events", tags=["events"])


def _authenticate_stream_token(request: Request, token: str | None) -> User:
    raw_token = token
    if not raw_token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.lower().startswith("bearer "):
            raw_token = auth_header[7:].strip()
    if not raw_token:
        raise UnauthorizedError(
            "authentication_required",
            "Authentication credentials were not provided.",
        )
    try:
        claims = decode_access_token(raw_token)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("token_expired", "Access token has expired.") from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError("invalid_token", "Access token is invalid.") from exc

    session = SessionLocal()
    try:
        set_tenant_context(session, claims.organisation_id)
        user = session.get(User, claims.user_id)
        if (
            user is None
            or not user.is_active
            or user.organisation_id != claims.organisation_id
        ):
            raise UnauthorizedError("invalid_token", "Access token is invalid.")
        org = user.organisation
        if org is None or not org.is_active:
            raise UnauthorizedError("invalid_token", "Access token is invalid.")
        session.expunge(user)
        return user
    finally:
        clear_tenant_context(session)
        session.close()


@router.get("/stream", summary="Subscribe to tenant-scoped real-time events (SSE)")
async def stream_events(
    request: Request,
    token: str | None = Query(default=None),
) -> StreamingResponse:
    user = _authenticate_stream_token(request, token)
    org_id = str(user.organisation_id)
    channel = channel_for_organisation(org_id)
    settings = get_settings()

    async def event_generator():
        yield f"event: connected\ndata: {json.dumps({'tenant_id': org_id})}\n\n"
        client = aioredis.from_url(settings.redis_url, decode_responses=True)
        pubsub = client.pubsub()
        try:
            await pubsub.subscribe(channel)
            while True:
                if await request.is_disconnected():
                    break
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=15.0
                )
                if message is not None and message.get("type") == "message":
                    raw_data = message.get("data", "{}")
                    try:
                        parsed = json.loads(raw_data)
                        event_id = parsed.get("event_id", "")
                        event_type = parsed.get("event_type", "message")
                    except ValueError:
                        event_id = ""
                        event_type = "message"
                    yield f"id: {event_id}\nevent: {event_type}\ndata: {raw_data}\n\n"
                else:
                    yield ": keepalive\n\n"
                await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            pass
        except Exception as exc:  # noqa: BLE001
            logger.warning("sse_stream_error", extra={"error": str(exc)})
            yield f"event: error\ndata: {json.dumps({'detail': 'stream_interrupted'})}\n\n"
        finally:
            try:
                await pubsub.unsubscribe(channel)
                await pubsub.aclose()
                await client.aclose()
            except Exception:  # noqa: BLE001
                pass

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/recent", summary="List recent persisted outbox events for the tenant")
def list_recent_events(
    actor: CurrentUser,
    session: DbSession,
    since: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[dict[str, Any]]:
    stmt = select(OutboxEvent).where(
        OutboxEvent.organisation_id == actor.organisation_id
    )
    if since is not None:
        stmt = stmt.where(OutboxEvent.updated_at >= since)
    stmt = stmt.order_by(OutboxEvent.updated_at.desc()).limit(limit)
    rows = session.scalars(stmt).all()
    return [
        {
            "event_id": str(row.id),
            "event_type": row.event_type,
            "aggregate_type": row.aggregate_type,
            "aggregate_id": str(row.aggregate_id),
            "status": row.status,
            "payload": row.event_payload,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        for row in rows
    ]
