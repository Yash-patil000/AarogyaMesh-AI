"""Schemas for application and simulation activity logs."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.common import SIMULATION_NOTICE


class ActivityLogOut(BaseModel):
    """Single chronological activity log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_type: str
    severity: str
    facility_id: UUID | None
    request_id: UUID | None
    message: str
    metadata_json: dict[str, Any]
    created_at: datetime


class ActivityLogListResponse(BaseModel):
    """Paginated activity log listing."""

    items: list[ActivityLogOut]
    total: int
    limit: int
    offset: int
    data_notice: str = SIMULATION_NOTICE
