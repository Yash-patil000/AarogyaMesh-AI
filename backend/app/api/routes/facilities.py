"""Facility directory, synthetic availability, and dashboard summary endpoints."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import (
    get_app_session_factory,
    get_app_settings,
    get_facility_repository,
)
from app.core.config import Settings
from app.core.database import session_scope
from app.core.exceptions import NotFoundError
from app.repositories.facility_repository import FacilityRepository
from app.schemas.facility import (
    DashboardSummaryResponse,
    FacilityListResponse,
    FacilityOut,
    ResourceTotalsOut,
)
from app.services.geo_service import haversine_km, resolve_origin_coordinates
from app.services.simulation_service import facility_to_schema

router = APIRouter(tags=["Facilities & Dashboard"])


@router.get(
    "/facilities",
    response_model=FacilityListResponse,
    summary="List and filter fictional facilities with synthetic availability",
)
def list_facilities(
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    facility_repo: Annotated[FacilityRepository, Depends(get_facility_repository)],
    search: str | None = Query(default=None, max_length=120),
    locality: str | None = Query(default=None, max_length=120),
    operational_status: Literal["operational", "strained", "depleted"] | None = None,
    min_icu: int = Query(default=0, ge=0),
    min_general: int = Query(default=0, ge=0),
    min_oxygen: int = Query(default=0, ge=0),
    origin_locality: str | None = Query(default=None, max_length=120),
    origin_lat: float | None = Query(default=None, ge=19.70, le=20.05),
    origin_lng: float | None = Query(default=None, ge=75.10, le=75.55),
    max_radius_km: float | None = Query(default=None, gt=0.1, le=150.0),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> FacilityListResponse:
    """Retrieve fictional facilities filtered by resource minimums, status, and optional radius."""
    has_origin = bool(origin_locality) or (origin_lat is not None and origin_lng is not None)
    resolved_coords = (
        resolve_origin_coordinates(origin_locality or "Kranti Chowk", origin_lat, origin_lng)
        if has_origin
        else None
    )

    with session_scope(session_factory) as session:
        # When max_radius_km is active, filter in Python after DB attribute filtering
        fetch_limit = 500 if (has_origin and max_radius_km is not None) else limit
        fetch_offset = 0 if (has_origin and max_radius_km is not None) else offset
        items, total = facility_repo.list_facilities(
            session,
            search=search,
            locality=locality,
            operational_status=operational_status,
            min_icu=min_icu,
            min_general=min_general,
            min_oxygen=min_oxygen,
            limit=fetch_limit,
            offset=fetch_offset,
        )

        schemas: list[FacilityOut] = []
        for fac in items:
            dist = (
                haversine_km(
                    resolved_coords[0],
                    resolved_coords[1],
                    fac.latitude,
                    fac.longitude,
                )
                if resolved_coords is not None
                else None
            )
            if max_radius_km is not None and dist is not None and dist > max_radius_km:
                continue
            schemas.append(facility_to_schema(fac, distance_km=dist))

        if resolved_coords is not None:
            schemas.sort(key=lambda f: f.distance_km if f.distance_km is not None else 9999.0)

        if has_origin and max_radius_km is not None:
            total = len(schemas)
            schemas = schemas[offset : offset + limit]

    return FacilityListResponse(items=schemas, total=total, limit=limit, offset=offset)


@router.get(
    "/facilities/{facility_id}",
    response_model=FacilityOut,
    summary="Get a single fictional facility and its synthetic resources",
)
def get_facility(
    facility_id: UUID,
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    facility_repo: Annotated[FacilityRepository, Depends(get_facility_repository)],
    origin_locality: str | None = Query(default=None, max_length=120),
) -> FacilityOut:
    """Fetch a single fictional facility by UUID."""
    with session_scope(session_factory) as session:
        fac = facility_repo.get_by_id(session, facility_id)
        if fac is None or fac.synthetic_resource is None:
            raise NotFoundError("Facility", facility_id)

        dist = None
        if origin_locality:
            lat, lng = resolve_origin_coordinates(origin_locality)
            dist = haversine_km(lat, lng, fac.latitude, fac.longitude)
        return facility_to_schema(fac, distance_km=dist)


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummaryResponse,
    summary="Aggregate synthetic resource KPIs for the dashboard",
)
def get_dashboard_summary(
    session_factory: Annotated[sessionmaker[Session], Depends(get_app_session_factory)],
    facility_repo: Annotated[FacilityRepository, Depends(get_facility_repository)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> DashboardSummaryResponse:
    """Return aggregate synthetic counts and request status counters."""
    with session_scope(session_factory) as session:
        agg = facility_repo.get_dashboard_aggregates(session)

    req_counts = agg["request_counts"]
    gemini_ready = bool(settings.gemini_api_key and settings.gemini_api_key.strip())
    stage_msg = (
        f"Step 5 LangGraph + Google Gemini ({settings.gemini_model}) with deterministic fallback"
        if gemini_ready
        else "Step 5 LangGraph Agent (GEMINI_API_KEY not set — deterministic fallback active)"
    )
    return DashboardSummaryResponse(
        target_district="Chhatrapati Sambhajinagar",
        facility_count=agg["facility_count"],
        status_breakdown=agg["status_breakdown"],
        totals=ResourceTotalsOut(**agg["totals"]),
        active_requests_count=req_counts["active"],
        reassessed_requests_count=req_counts["reassessed"],
        unfulfilled_requests_count=req_counts["unfulfilled"],
        matching_engine_stage=stage_msg,
    )
