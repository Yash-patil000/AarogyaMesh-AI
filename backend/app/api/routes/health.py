"""Liveness and PostgreSQL readiness probe endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_app_session_factory, get_app_settings
from app.core.config import Settings
from app.models import FictionalFacility
from app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(tags=["Health & Probes"])


@router.get("/health", response_model=HealthResponse, summary="Liveness check")
def health_check(
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> HealthResponse:
    """Verify FastAPI process liveness without external dependencies."""
    return HealthResponse(
        status="healthy",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/ready", response_model=ReadinessResponse, summary="Readiness check")
def readiness_check(
    settings: Annotated[Settings, Depends(get_app_settings)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
) -> ReadinessResponse:
    """Verify PostgreSQL connectivity and verify seeded fictional facilities exist."""
    with session_factory() as session:
        session.execute(text("SELECT 1"))
        seeded_count = int(
            session.scalar(select(func.count()).select_from(FictionalFacility)) or 0
        )

    return ReadinessResponse(
        status="ready" if seeded_count > 0 else "degraded",
        database_status="connected",
        database_target=settings.safe_database_target,
        seeded_facilities=seeded_count,
        timestamp=datetime.now(timezone.utc),
    )
