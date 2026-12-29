from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: str
    timestamp: datetime


class ReadinessChecks(BaseModel):
    database: Literal["ok", "unavailable"]
    postgis: Literal["enabled", "missing", "unknown"]
    postgis_version: str | None
    queue_depth: dict[str, int] = {}
    active_workers: list[str] = []


class ReadinessResponse(BaseModel):
    status: Literal["ok", "not_ready"]
    service: str
    version: str
    checks: ReadinessChecks
    timestamp: datetime
