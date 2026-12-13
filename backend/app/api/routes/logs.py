"""Application and simulation activity log endpoints."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_activity_log_repository, get_app_session_factory
from app.core.database import session_scope
from app.repositories.log_repository import ActivityLogRepository
from app.schemas.log import ActivityLogListResponse, ActivityLogOut

router = APIRouter(prefix="/logs", tags=["Activity Logs"])


@router.get(
    "",
    response_model=ActivityLogListResponse,
    summary="List chronological application and simulation activity logs",
)
def list_activity_logs(
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    log_repo: Annotated[ActivityLogRepository, Depends(get_activity_log_repository)],
    event_type: str | None = Query(default=None, max_length=64),
    severity: Literal["info", "warning", "critical"] | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ActivityLogListResponse:
    """Retrieve paginated activity audit entries."""
    with session_scope(session_factory) as session:
        items, total = log_repo.list_logs(
            session,
            event_type=event_type,
            severity=severity,
            limit=limit,
            offset=offset,
        )
        serialized = [ActivityLogOut.model_validate(item) for item in items]

    return ActivityLogListResponse(
        items=serialized, total=total, limit=limit, offset=offset
    )
