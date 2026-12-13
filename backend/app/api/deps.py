"""FastAPI dependency providers for settings, sessions, repositories, and services."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import get_session_factory
from app.repositories.facility_repository import FacilityRepository
from app.repositories.log_repository import ActivityLogRepository
from app.services.agent.graph import LangGraphResourceAgent
from app.services.request_service import RequestService
from app.services.simulation_service import SimulationService


def get_app_settings() -> Settings:
    """Return cached application configuration."""
    return get_settings()


def get_app_session_factory() -> sessionmaker[Session]:
    """Return SQLAlchemy session factory (overridable in isolated tests)."""
    return get_session_factory()


def get_facility_repository() -> FacilityRepository:
    return FacilityRepository()


def get_activity_log_repository() -> ActivityLogRepository:
    return ActivityLogRepository()


def get_langgraph_agent() -> LangGraphResourceAgent:
    return LangGraphResourceAgent()


def get_request_service(
    agent: Annotated[LangGraphResourceAgent, Depends(get_langgraph_agent)],
) -> RequestService:
    return RequestService(agent=agent)


def get_simulation_service(
    request_service: Annotated[RequestService, Depends(get_request_service)],
) -> SimulationService:
    return SimulationService(request_service=request_service)
