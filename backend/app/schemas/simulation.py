"""Schemas for synthetic resource simulation mutations, scenarios, and reset."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import SIMULATION_NOTICE
from app.schemas.facility import FacilityOut, ResourceTotalsOut


class FacilityResourceUpdate(BaseModel):
    """Manual modification of a fictional facility's synthetic resources."""

    icu_beds_available: int | None = Field(default=None, ge=0)
    general_beds_available: int | None = Field(default=None, ge=0)
    oxygen_units_available: int | None = Field(default=None, ge=0)
    operational_status: Literal["operational", "strained", "depleted"] | None = None
    reason: str = Field(default="Manual simulation adjustment", min_length=2, max_length=250)

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> FacilityResourceUpdate:
        if (
            self.icu_beds_available is None
            and self.general_beds_available is None
            and self.oxygen_units_available is None
            and self.operational_status is None
        ):
            raise ValueError(
                "At least one synthetic resource field or operational_status must be supplied."
            )
        return self


class SimulationMutationResponse(BaseModel):
    """Result of updating a facility's synthetic resource availability."""

    facility: FacilityOut
    reassessment_triggered: bool
    reassessed_requests_count: int
    reassessed_request_ids: list[UUID]
    message: str
    data_notice: str = SIMULATION_NOTICE


class ScenarioTriggerRequest(BaseModel):
    """Optional parameters when triggering a preset simulation scenario."""

    facility_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=250)


class ScenarioResultResponse(BaseModel):
    """Outcome of running a preset simulation scenario."""

    scenario_name: str
    affected_facilities_count: int
    affected_facilities: list[FacilityOut]
    reassessment_triggered: bool
    reassessed_requests_count: int
    reassessed_request_ids: list[UUID]
    message: str
    data_notice: str = SIMULATION_NOTICE


class SimulationResetResponse(BaseModel):
    """Outcome of restoring all facilities to baseline synthetic availability."""

    facilities_restored: int
    requests_preserved: int
    reset_behavior: str
    totals: ResourceTotalsOut
    message: str
    data_notice: str = SIMULATION_NOTICE
