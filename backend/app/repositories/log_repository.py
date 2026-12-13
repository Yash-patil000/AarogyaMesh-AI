"""Repository layer for application and simulation activity logs."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ActivityLog


class ActivityLogRepository:
    """Encapsulates queries and inserts for activity_logs."""

    def add_log(
        self,
        session: Session,
        *,
        event_type: str,
        severity: str,
        message: str,
        facility_id: UUID | None = None,
        request_id: UUID | None = None,
        metadata_json: dict[str, Any] | None = None,
    ) -> ActivityLog:
        entry = ActivityLog(
            event_type=event_type,
            severity=severity,
            facility_id=facility_id,
            request_id=request_id,
            message=message,
            metadata_json=metadata_json or {},
        )
        session.add(entry)
        return entry

    def list_logs(
        self,
        session: Session,
        *,
        event_type: str | None = None,
        severity: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[ActivityLog], int]:
        stmt = select(ActivityLog)
        count_stmt = select(func.count()).select_from(ActivityLog)

        if event_type and event_type.strip():
            ev = event_type.strip()
            stmt = stmt.where(ActivityLog.event_type == ev)
            count_stmt = count_stmt.where(ActivityLog.event_type == ev)
        if severity and severity.strip():
            sev = severity.strip().lower()
            stmt = stmt.where(ActivityLog.severity == sev)
            count_stmt = count_stmt.where(ActivityLog.severity == sev)

        total = int(session.scalar(count_stmt) or 0)
        items = list(
            session.scalars(
                stmt.order_by(ActivityLog.created_at.desc())
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return items, total
