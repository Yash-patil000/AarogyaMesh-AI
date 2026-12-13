"""Schemas for simulated resource requests, matching results, and reassessments."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import DISTANCE_METHOD_NOTE, SIMULATION_NOTICE


class ResourceRequestCreate(BaseModel):
    """Input payload for submitting a simulated healthcare resource request."""

    raw_query: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description=(
            "Natural-language request interpreted by the LangGraph + Gemini agent "
            "(or deterministic parser in fallback mode). Structured fields override "
            "extracted values when explicitly provided."
        ),
    )
    origin_locality: str | None = Field(default=None, min_length=2, max_length=120)
    origin_lat: float | None = Field(default=None, ge=19.70, le=20.05)
    origin_lng: float | None = Field(default=None, ge=75.10, le=75.55)
    req_icu_beds: int | None = Field(default=None, ge=0, le=100)
    req_general_beds: int | None = Field(default=None, ge=0, le=500)
    req_oxygen_units: int | None = Field(default=None, ge=0, le=200)
    max_radius_km: float | None = Field(default=None, gt=0.5, le=100.0)

    @model_validator(mode="after")
    def validate_request_inputs(self) -> ResourceRequestCreate:
        # If the caller explicitly provided all three resource counts and all are 0, reject immediately
        explicit_counts = (self.req_icu_beds, self.req_general_beds, self.req_oxygen_units)
        if all(val is not None for val in explicit_counts) and sum(
            val for val in explicit_counts if val is not None
        ) <= 0:
            raise ValueError(
                "At least one requested resource count (ICU, general bed, or oxygen) must be > 0."
            )
        if (self.origin_lat is None) ^ (self.origin_lng is None):
            raise ValueError(
                "Provide both origin_lat and origin_lng together, or omit both to resolve by locality."
            )
        return self


class FacilityCandidateOut(BaseModel):
    """Ranked candidate facility summary returned in recommendations/alternatives."""

    facility_id: UUID
    facility_code: str
    name: str
    locality: str
    facility_tier: str
    operational_status: str
    distance_km: float
    distance_method: str = DISTANCE_METHOD_NOTE
    score: float
    icu_beds_available: int
    general_beds_available: int
    oxygen_units_available: int
    is_fictional: bool = True
    is_synthetic: bool = True


class ReassessmentHistoryOut(BaseModel):
    """Audit record of an autonomous facility switch."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trigger_facility_id: UUID | None
    previous_facility_id: UUID | None
    new_facility_id: UUID | None
    trigger_reason: str
    reasoning_mode: str
    explanation: str
    created_at: datetime


class AgentExecutionLogOut(BaseModel):
    """Step-by-step execution trace entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    run_sequence: int
    trigger_type: str
    step_name: str
    tool_name: str | None
    step_input: dict[str, Any]
    step_output: dict[str, Any]
    reasoning_mode: str
    duration_ms: int
    created_at: datetime


class ResourceRequestOut(BaseModel):
    """Full simulated request and deterministic/AI recommendation response."""

    id: UUID
    raw_query: str
    origin_locality: str
    origin_lat: float
    origin_lng: float
    req_icu_beds: int
    req_general_beds: int
    req_oxygen_units: int
    recommended_facility_id: UUID | None
    recommended_facility: FacilityCandidateOut | None = None
    alternative_facilities: list[FacilityCandidateOut]
    reasoning_mode: str
    fallback_reason: str | None
    matching_note: str
    explanation: str
    status: str
    reassessment_count: int
    reassessments: list[ReassessmentHistoryOut] = Field(default_factory=list)
    execution_logs: list[AgentExecutionLogOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    data_notice: str = SIMULATION_NOTICE


class ResourceRequestListResponse(BaseModel):
    """Paginated list of simulated requests."""

    items: list[ResourceRequestOut]
    total: int
    limit: int
    offset: int
    data_notice: str = SIMULATION_NOTICE
