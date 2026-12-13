"""Repository layer for fictional facilities and synthetic resource telemetry."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import FictionalFacility, ResourceRequest, SyntheticResource


class FacilityRepository:
    """Encapsulates read/write queries on fictional_facilities and synthetic_resources."""

    def list_facilities(
        self,
        session: Session,
        *,
        search: str | None = None,
        locality: str | None = None,
        operational_status: str | None = None,
        min_icu: int = 0,
        min_general: int = 0,
        min_oxygen: int = 0,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[FictionalFacility], int]:
        """Return filtered fictional facilities joined with synthetic resources."""
        base_stmt = (
            select(FictionalFacility)
            .join(
                SyntheticResource,
                SyntheticResource.facility_id == FictionalFacility.id,
            )
            .options(joinedload(FictionalFacility.synthetic_resource))
        )

        filters = []
        if search and search.strip():
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    FictionalFacility.name.ilike(term),
                    FictionalFacility.locality.ilike(term),
                    FictionalFacility.facility_code.ilike(term),
                    FictionalFacility.facility_tier.ilike(term),
                )
            )
        if locality and locality.strip():
            filters.append(FictionalFacility.locality.ilike(f"%{locality.strip()}%"))
        if operational_status and operational_status.strip():
            filters.append(
                SyntheticResource.operational_status == operational_status.strip().lower()
            )
        if min_icu > 0:
            filters.append(SyntheticResource.icu_beds_available >= min_icu)
        if min_general > 0:
            filters.append(SyntheticResource.general_beds_available >= min_general)
        if min_oxygen > 0:
            filters.append(SyntheticResource.oxygen_units_available >= min_oxygen)

        if filters:
            base_stmt = base_stmt.where(*filters)

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int(session.scalar(count_stmt) or 0)

        rows_stmt = (
            base_stmt.order_by(FictionalFacility.facility_code.asc())
            .limit(limit)
            .offset(offset)
        )
        items = list(session.scalars(rows_stmt).unique().all())
        return items, total

    def get_all_with_resources(self, session: Session) -> list[FictionalFacility]:
        """Return every fictional facility ordered by facility_code."""
        stmt = (
            select(FictionalFacility)
            .join(
                SyntheticResource,
                SyntheticResource.facility_id == FictionalFacility.id,
            )
            .options(joinedload(FictionalFacility.synthetic_resource))
            .order_by(FictionalFacility.facility_code.asc())
        )
        return list(session.scalars(stmt).unique().all())

    def get_by_id(
        self, session: Session, facility_id: UUID
    ) -> FictionalFacility | None:
        """Fetch a single fictional facility and its synthetic resources by UUID."""
        stmt = (
            select(FictionalFacility)
            .options(joinedload(FictionalFacility.synthetic_resource))
            .where(FictionalFacility.id == facility_id)
        )
        return session.scalar(stmt)

    def get_dashboard_aggregates(self, session: Session) -> dict[str, Any]:
        """Compute aggregate synthetic resource totals and request status counts."""
        agg_row = session.execute(
            select(
                func.count(FictionalFacility.id),
                func.coalesce(func.sum(SyntheticResource.icu_beds_total), 0),
                func.coalesce(func.sum(SyntheticResource.icu_beds_available), 0),
                func.coalesce(func.sum(SyntheticResource.general_beds_total), 0),
                func.coalesce(func.sum(SyntheticResource.general_beds_available), 0),
                func.coalesce(func.sum(SyntheticResource.oxygen_units_total), 0),
                func.coalesce(func.sum(SyntheticResource.oxygen_units_available), 0),
            ).join(
                SyntheticResource,
                SyntheticResource.facility_id == FictionalFacility.id,
            )
        ).one()

        status_rows = session.execute(
            select(
                SyntheticResource.operational_status,
                func.count(SyntheticResource.id),
            ).group_by(SyntheticResource.operational_status)
        ).all()
        status_breakdown = {"operational": 0, "strained": 0, "depleted": 0}
        for status_key, count in status_rows:
            status_breakdown[str(status_key)] = int(count)

        req_rows = session.execute(
            select(ResourceRequest.status, func.count(ResourceRequest.id)).group_by(
                ResourceRequest.status
            )
        ).all()
        req_counts = {"active": 0, "reassessed": 0, "unfulfilled": 0}
        for req_status, count in req_rows:
            req_counts[str(req_status)] = int(count)

        return {
            "facility_count": int(agg_row[0]),
            "totals": {
                "icu_beds_total": int(agg_row[1]),
                "icu_beds_available": int(agg_row[2]),
                "general_beds_total": int(agg_row[3]),
                "general_beds_available": int(agg_row[4]),
                "oxygen_units_total": int(agg_row[5]),
                "oxygen_units_available": int(agg_row[6]),
            },
            "status_breakdown": status_breakdown,
            "request_counts": req_counts,
        }
