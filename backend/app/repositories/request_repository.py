"""Repository layer for simulated resource requests and reassessment history."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import AgentExecutionLog, ReassessmentHistory, ResourceRequest


class RequestRepository:
    """Encapsulates queries on resource_requests and related trace tables."""

    def get_by_id(
        self, session: Session, request_id: UUID
    ) -> ResourceRequest | None:
        """Fetch a request with recommended facility, reassessments, and logs."""
        stmt = (
            select(ResourceRequest)
            .options(
                joinedload(ResourceRequest.recommended_facility),
                joinedload(ResourceRequest.reassessments),
                joinedload(ResourceRequest.execution_logs),
            )
            .where(ResourceRequest.id == request_id)
        )
        return session.scalars(stmt).unique().first()

    def list_requests(
        self,
        session: Session,
        *,
        status: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[ResourceRequest], int]:
        """List simulated requests ordered by most recently updated."""
        stmt = select(ResourceRequest).options(
            joinedload(ResourceRequest.recommended_facility),
            joinedload(ResourceRequest.reassessments),
            joinedload(ResourceRequest.execution_logs),
        )
        count_stmt = select(func.count()).select_from(ResourceRequest)

        if status and status.strip():
            normalized = status.strip().lower()
            stmt = stmt.where(ResourceRequest.status == normalized)
            count_stmt = count_stmt.where(ResourceRequest.status == normalized)

        total = int(session.scalar(count_stmt) or 0)
        items = list(
            session.scalars(
                stmt.order_by(ResourceRequest.updated_at.desc())
                .limit(limit)
                .offset(offset)
            )
            .unique()
            .all()
        )
        return items, total

    def list_active_requests(
        self,
        session: Session,
        *,
        facility_id: UUID | None = None,
    ) -> list[ResourceRequest]:
        """Return active or reassessed requests optionally filtered by recommended facility."""
        stmt = (
            select(ResourceRequest)
            .where(ResourceRequest.status.in_(["active", "reassessed"]))
            .order_by(ResourceRequest.created_at.asc())
        )
        if facility_id is not None:
            stmt = stmt.where(ResourceRequest.recommended_facility_id == facility_id)
        return list(session.scalars(stmt).all())

    def get_next_run_sequence(self, session: Session, request_id: UUID) -> int:
        """Return next integer run_sequence for agent_execution_logs."""
        max_seq = session.scalar(
            select(func.coalesce(func.max(AgentExecutionLog.run_sequence), 0)).where(
                AgentExecutionLog.request_id == request_id
            )
        )
        return int(max_seq or 0) + 1

    def add_reassessment(
        self, session: Session, reassessment: ReassessmentHistory
    ) -> None:
        session.add(reassessment)

    def add_execution_log(
        self, session: Session, log_entry: AgentExecutionLog
    ) -> None:
        session.add(log_entry)
