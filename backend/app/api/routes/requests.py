"""Simulated resource request lifecycle endpoints."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_app_session_factory, get_request_service
from app.schemas.request import (
    ResourceRequestCreate,
    ResourceRequestListResponse,
    ResourceRequestOut,
)
from app.services.request_service import RequestService

router = APIRouter(prefix="/requests", tags=["Simulated Requests"])


@router.post(
    "",
    response_model=ResourceRequestOut,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a simulated resource request for deterministic matching",
)
def create_resource_request(
    payload: ResourceRequestCreate,
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    request_service: Annotated[RequestService, Depends(get_request_service)],
) -> ResourceRequestOut:
    """Evaluate structured resource requirements deterministically and persist trace."""
    return request_service.submit_request(session_factory, payload)


@router.get(
    "",
    response_model=ResourceRequestListResponse,
    summary="List simulated resource requests",
)
def list_resource_requests(
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    request_service: Annotated[RequestService, Depends(get_request_service)],
    status_filter: Literal["active", "reassessed", "unfulfilled"] | None = Query(
        default=None, alias="status"
    ),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ResourceRequestListResponse:
    """Retrieve paginated simulated requests with recommendations and timelines."""
    items, total = request_service.list_requests(
        session_factory, status=status_filter, limit=limit, offset=offset
    )
    return ResourceRequestListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/{request_id}",
    response_model=ResourceRequestOut,
    summary="Retrieve a simulated request with reassessment history and logs",
)
def get_resource_request(
    request_id: UUID,
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    request_service: Annotated[RequestService, Depends(get_request_service)],
) -> ResourceRequestOut:
    """Fetch full details of a single simulated request by UUID."""
    return request_service.get_request(session_factory, request_id)
