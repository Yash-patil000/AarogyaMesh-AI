"""Shared Pydantic constants and error/pagination schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

SIMULATION_NOTICE = (
    "SIMULATION ONLY — Fictional facilities and synthetic resource availability "
    "for Chhatrapati Sambhajinagar. Not for clinical triage or emergency dispatch."
)

DISTANCE_METHOD_NOTE = (
    "Straight-line Haversine estimate in kilometers (not road travel distance)."
)


class ErrorResponse(BaseModel):
    """Consistent error envelope returned across all failed API calls."""

    error: str
    detail: str
    code: str
    request_id: str | None = Field(default=None)
