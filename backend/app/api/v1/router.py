from fastapi import APIRouter

from app.api.v1.endpoints import (
    audit_events,
    auth,
    health,
    ingestion,
    organisations,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(organisations.router)
api_router.include_router(audit_events.router)
api_router.include_router(ingestion.router)
