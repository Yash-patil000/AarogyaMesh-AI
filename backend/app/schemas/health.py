"""Health and readiness probe schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import SIMULATION_NOTICE


class HealthResponse(BaseModel):
    """Liveness probe response."""

    status: str
    service: str
    version: str
    environment: str
    simulation_only: bool = True
    data_notice: str = SIMULATION_NOTICE
    timestamp: datetime


class ReadinessResponse(BaseModel):
    """Readiness probe verifying PostgreSQL connectivity and baseline data."""

    status: str
    database_status: str
    database_target: str
    seeded_facilities: int
    simulation_only: bool = True
    data_notice: str = SIMULATION_NOTICE
    timestamp: datetime
