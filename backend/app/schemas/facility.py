"""Facility directory, synthetic resource, and dashboard summary schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.common import DISTANCE_METHOD_NOTE, SIMULATION_NOTICE


class FacilityDirectoryOut(BaseModel):
    """Static fictional facility directory attributes."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    facility_code: str
    name: str
    locality: str
    district_normalized: str
    latitude: float
    longitude: float
    facility_tier: str
    verification_status: str
    is_fictional: bool
    created_at: datetime


class SyntheticResourceOut(BaseModel):
    """Separated mutable synthetic resource availability snapshot."""

    model_config = ConfigDict(from_attributes=True)

    icu_beds_total: int
    icu_beds_available: int
    general_beds_total: int
    general_beds_available: int
    oxygen_units_total: int
    oxygen_units_available: int
    baseline_icu_available: int
    baseline_general_available: int
    baseline_oxygen_available: int
    operational_status: str
    is_synthetic: bool
    updated_at: datetime


class FacilityOut(BaseModel):
    """Combined API representation preserving directory vs. synthetic separation."""

    id: UUID
    directory: FacilityDirectoryOut
    resources: SyntheticResourceOut
    distance_km: float | None = None
    distance_note: str = DISTANCE_METHOD_NOTE
    data_notice: str = SIMULATION_NOTICE


class FacilityListResponse(BaseModel):
    """Paginated facility search response."""

    items: list[FacilityOut]
    total: int
    limit: int
    offset: int
    data_notice: str = SIMULATION_NOTICE


class ResourceTotalsOut(BaseModel):
    """Aggregate synthetic resource availability across facilities."""

    icu_beds_total: int
    icu_beds_available: int
    general_beds_total: int
    general_beds_available: int
    oxygen_units_total: int
    oxygen_units_available: int


class DashboardSummaryResponse(BaseModel):
    """High-level KPI summary for the dashboard."""

    target_district: str
    facility_count: int
    status_breakdown: dict[str, int]
    totals: ResourceTotalsOut
    active_requests_count: int
    reassessed_requests_count: int
    unfulfilled_requests_count: int
    matching_engine_stage: str
    data_notice: str = SIMULATION_NOTICE
