"""Synthetic resource simulation and reset endpoints."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_app_session_factory, get_simulation_service
from app.schemas.simulation import (
    FacilityResourceUpdate,
    ScenarioResultResponse,
    ScenarioTriggerRequest,
    SimulationMutationResponse,
    SimulationResetResponse,
)
from app.services.simulation_service import SimulationService

router = APIRouter(prefix="/simulation", tags=["Simulation Engine"])


@router.patch(
    "/facilities/{facility_id}",
    response_model=SimulationMutationResponse,
    summary="Modify a fictional facility's synthetic resource availability",
)
def update_facility_resources(
    facility_id: UUID,
    payload: FacilityResourceUpdate,
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    simulation_service: Annotated[SimulationService, Depends(get_simulation_service)],
) -> SimulationMutationResponse:
    """Update synthetic resource availability, commit, and reevaluate impacted requests."""
    return simulation_service.update_facility_resources(
        session_factory, facility_id, payload
    )


@router.post(
    "/scenarios/{scenario_name}",
    response_model=ScenarioResultResponse,
    summary="Trigger a preset simulation scenario (depletion, demand_surge, resource_recovery)",
)
def trigger_simulation_scenario(
    scenario_name: str,
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    simulation_service: Annotated[SimulationService, Depends(get_simulation_service)],
    payload: ScenarioTriggerRequest | None = Body(default=None),
) -> ScenarioResultResponse:
    """Execute a preset simulation scenario and trigger post-commit reassessment."""
    return simulation_service.trigger_scenario(session_factory, scenario_name, payload)


@router.post(
    "/reset",
    response_model=SimulationResetResponse,
    summary="Reset all synthetic facilities to seeded baseline availability",
)
def reset_simulation(
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    simulation_service: Annotated[SimulationService, Depends(get_simulation_service)],
) -> SimulationResetResponse:
    """Restore baseline synthetic counts while preserving historical audit logs."""
    return simulation_service.reset_simulation(session_factory)
