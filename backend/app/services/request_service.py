"""Service layer for simulated requests and post-commit reassessment hooks."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import session_scope
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.models import AgentExecutionLog, ReassessmentHistory, ResourceRequest
from app.repositories.facility_repository import FacilityRepository
from app.repositories.log_repository import ActivityLogRepository
from app.repositories.request_repository import RequestRepository
from app.schemas.common import DISTANCE_METHOD_NOTE, SIMULATION_NOTICE
from app.schemas.request import (
    AgentExecutionLogOut,
    FacilityCandidateOut,
    ReassessmentHistoryOut,
    ResourceRequestCreate,
    ResourceRequestOut,
)
from app.services.geo_service import haversine_km, resolve_origin_coordinates
from app.services.matching_service import (
    DeterministicResourceMatcher,
    ResourceMatcherInterface,
)

logger = get_logger(__name__)


class RequestService:
    """Manages simulated request creation, deterministic matching, and reassessment."""

    def __init__(
        self,
        matcher: ResourceMatcherInterface | None = None,
        facility_repo: FacilityRepository | None = None,
        request_repo: RequestRepository | None = None,
        log_repo: ActivityLogRepository | None = None,
    ) -> None:
        self.matcher: ResourceMatcherInterface = matcher or DeterministicResourceMatcher()
        self.facility_repo = facility_repo or FacilityRepository()
        self.request_repo = request_repo or RequestRepository()
        self.log_repo = log_repo or ActivityLogRepository()

    def submit_request(
        self,
        session_factory: sessionmaker[Session],
        payload: ResourceRequestCreate,
    ) -> ResourceRequestOut:
        """Evaluate a new simulated request and persist its recommendation atomically."""
        origin_lat, origin_lng = resolve_origin_coordinates(
            payload.origin_locality, payload.origin_lat, payload.origin_lng
        )

        # Read facility snapshot inside short read transaction and close before matching
        with session_scope(session_factory) as read_session:
            facilities = self.facility_repo.get_all_with_resources(read_session)

        decision = self.matcher.evaluate(
            facilities=facilities,
            raw_query=payload.raw_query,
            origin_locality=payload.origin_locality,
            origin_lat=origin_lat,
            origin_lng=origin_lng,
            req_icu=payload.req_icu_beds,
            req_general=payload.req_general_beds,
            req_oxygen=payload.req_oxygen_units,
            max_radius_km=payload.max_radius_km,
            trigger_type="initial_request",
        )

        with session_scope(session_factory) as write_session:
            req_entity = ResourceRequest(
                raw_query=payload.raw_query,
                origin_locality=payload.origin_locality,
                origin_lat=origin_lat,
                origin_lng=origin_lng,
                req_icu_beds=payload.req_icu_beds,
                req_general_beds=payload.req_general_beds,
                req_oxygen_units=payload.req_oxygen_units,
                recommended_facility_id=(
                    decision.recommended.facility_id if decision.recommended else None
                ),
                alternative_facilities=[alt.to_dict() for alt in decision.alternatives],
                reasoning_mode=decision.reasoning_mode,
                fallback_reason=decision.fallback_reason,
                explanation=decision.explanation,
                status=decision.status,
                reassessment_count=0,
            )
            write_session.add(req_entity)
            write_session.flush()

            for step in decision.trace_steps:
                self.request_repo.add_execution_log(
                    write_session,
                    AgentExecutionLog(
                        request_id=req_entity.id,
                        run_sequence=1,
                        trigger_type="initial_request",
                        step_name=step.step_name,
                        tool_name=step.tool_name,
                        step_input=step.step_input,
                        step_output=step.step_output,
                        reasoning_mode=step.reasoning_mode,
                        duration_ms=step.duration_ms,
                    ),
                )

            self.log_repo.add_log(
                write_session,
                event_type="resource_request_evaluated",
                severity="info" if decision.recommended else "warning",
                facility_id=req_entity.recommended_facility_id,
                request_id=req_entity.id,
                message=(
                    f"Simulated request evaluated via {decision.reasoning_mode}: "
                    f"status={decision.status}."
                ),
                metadata_json={
                    "origin_locality": payload.origin_locality,
                    "req_icu_beds": payload.req_icu_beds,
                    "req_general_beds": payload.req_general_beds,
                    "req_oxygen_units": payload.req_oxygen_units,
                    "recommended_facility_code": (
                        decision.recommended.facility_code
                        if decision.recommended
                        else None
                    ),
                },
            )
            request_id = req_entity.id

        return self.get_request(session_factory, request_id)

    def get_request(
        self, session_factory: sessionmaker[Session], request_id: UUID
    ) -> ResourceRequestOut:
        """Fetch a simulated request by UUID or raise NotFoundError."""
        with session_scope(session_factory) as session:
            req = self.request_repo.get_by_id(session, request_id)
            if req is None:
                raise NotFoundError("ResourceRequest", request_id)
            facilities = self.facility_repo.get_all_with_resources(session)
            fac_map = {fac.id: fac for fac in facilities}
            return self._to_schema(req, fac_map)

    def list_requests(
        self,
        session_factory: sessionmaker[Session],
        *,
        status: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[ResourceRequestOut], int]:
        """List paginated simulated requests."""
        with session_scope(session_factory) as session:
            items, total = self.request_repo.list_requests(
                session, status=status, limit=limit, offset=offset
            )
            facilities = self.facility_repo.get_all_with_resources(session)
            fac_map = {fac.id: fac for fac in facilities}
            return [self._to_schema(item, fac_map) for item in items], total

    def reevaluate_affected_requests(
        self,
        session_factory: sessionmaker[Session],
        *,
        trigger_facility_ids: list[UUID],
        trigger_reason: str,
    ) -> list[UUID]:
        """Post-commit hook: reevaluate active requests impacted by resource changes.

        Important architectural invariant: this method opens fresh short-lived
        sessions AFTER simulation mutations have committed so no DB transaction is
        held open during matching or future external AI calls.
        """
        with session_scope(session_factory) as read_session:
            facilities = self.facility_repo.get_all_with_resources(read_session)
            fac_map = {fac.id: fac for fac in facilities}
            active_requests = self.request_repo.list_active_requests(read_session)

            impacted: list[ResourceRequest] = []
            trigger_set = set(trigger_facility_ids)
            for req in active_requests:
                if req.recommended_facility_id is None:
                    continue
                if trigger_set and req.recommended_facility_id not in trigger_set:
                    continue
                rec_fac = fac_map.get(req.recommended_facility_id)
                if rec_fac is None or rec_fac.synthetic_resource is None:
                    impacted.append(req)
                    continue
                res = rec_fac.synthetic_resource
                if (
                    res.operational_status == "depleted"
                    or res.icu_beds_available < req.req_icu_beds
                    or res.general_beds_available < req.req_general_beds
                    or res.oxygen_units_available < req.req_oxygen_units
                ):
                    impacted.append(req)

        reassessed_ids: list[UUID] = []
        for req_snapshot in impacted:
            decision = self.matcher.evaluate(
                facilities=facilities,
                raw_query=req_snapshot.raw_query,
                origin_locality=req_snapshot.origin_locality,
                origin_lat=req_snapshot.origin_lat,
                origin_lng=req_snapshot.origin_lng,
                req_icu=req_snapshot.req_icu_beds,
                req_general=req_snapshot.req_general_beds,
                req_oxygen=req_snapshot.req_oxygen_units,
                max_radius_km=25.0,
                trigger_type="autonomous_reassessment",
            )

            with session_scope(session_factory) as write_session:
                req_db = self.request_repo.get_by_id(write_session, req_snapshot.id)
                if req_db is None:
                    continue

                prev_fac_id = req_db.recommended_facility_id
                new_fac_id = (
                    decision.recommended.facility_id if decision.recommended else None
                )
                req_db.recommended_facility_id = new_fac_id
                req_db.alternative_facilities = [
                    alt.to_dict() for alt in decision.alternatives
                ]
                req_db.reasoning_mode = decision.reasoning_mode
                req_db.fallback_reason = decision.fallback_reason
                req_db.explanation = decision.explanation
                req_db.status = decision.status
                req_db.reassessment_count += 1

                next_seq = self.request_repo.get_next_run_sequence(
                    write_session, req_db.id
                )
                for step in decision.trace_steps:
                    self.request_repo.add_execution_log(
                        write_session,
                        AgentExecutionLog(
                            request_id=req_db.id,
                            run_sequence=next_seq,
                            trigger_type="autonomous_reassessment",
                            step_name=step.step_name,
                            tool_name=step.tool_name,
                            step_input=step.step_input,
                            step_output=step.step_output,
                            reasoning_mode=step.reasoning_mode,
                            duration_ms=step.duration_ms,
                        ),
                    )

                self.request_repo.add_reassessment(
                    write_session,
                    ReassessmentHistory(
                        request_id=req_db.id,
                        trigger_facility_id=prev_fac_id,
                        previous_facility_id=prev_fac_id,
                        new_facility_id=new_fac_id,
                        trigger_reason=trigger_reason,
                        reasoning_mode=decision.reasoning_mode,
                        explanation=decision.explanation,
                    ),
                )

                self.log_repo.add_log(
                    write_session,
                    event_type="request_reassessed",
                    severity="warning" if new_fac_id else "critical",
                    facility_id=new_fac_id or prev_fac_id,
                    request_id=req_db.id,
                    message=(
                        f"Request {req_db.id} reassessed after resource change: "
                        f"status={decision.status}."
                    ),
                    metadata_json={
                        "previous_facility_id": str(prev_fac_id) if prev_fac_id else None,
                        "new_facility_id": str(new_fac_id) if new_fac_id else None,
                        "trigger_reason": trigger_reason,
                    },
                )
                reassessed_ids.append(req_db.id)

        if reassessed_ids:
            logger.info("Reassessed %d impacted simulated requests.", len(reassessed_ids))
        return reassessed_ids

    @staticmethod
    def _to_schema(req: ResourceRequest, fac_map: dict[UUID, object]) -> ResourceRequestOut:
        rec_candidate: FacilityCandidateOut | None = None
        if req.recommended_facility_id and req.recommended_facility_id in fac_map:
            fac = fac_map[req.recommended_facility_id]
            res = fac.synthetic_resource  # type: ignore[attr-defined]
            if res is not None:
                rec_candidate = FacilityCandidateOut(
                    facility_id=fac.id,  # type: ignore[attr-defined]
                    facility_code=fac.facility_code,  # type: ignore[attr-defined]
                    name=fac.name,  # type: ignore[attr-defined]
                    locality=fac.locality,  # type: ignore[attr-defined]
                    facility_tier=fac.facility_tier,  # type: ignore[attr-defined]
                    operational_status=res.operational_status,
                    distance_km=haversine_km(
                        req.origin_lat,
                        req.origin_lng,
                        fac.latitude,  # type: ignore[attr-defined]
                        fac.longitude,  # type: ignore[attr-defined]
                    ),
                    distance_method=DISTANCE_METHOD_NOTE,
                    score=1.0,
                    icu_beds_available=res.icu_beds_available,
                    general_beds_available=res.general_beds_available,
                    oxygen_units_available=res.oxygen_units_available,
                    is_fictional=True,
                    is_synthetic=True,
                )

        alternatives = [
            FacilityCandidateOut(**alt) for alt in (req.alternative_facilities or [])
        ]
        reassessments = sorted(req.reassessments, key=lambda r: r.created_at)
        logs = sorted(req.execution_logs, key=lambda l: (l.run_sequence, l.created_at))

        return ResourceRequestOut(
            id=req.id,
            raw_query=req.raw_query,
            origin_locality=req.origin_locality,
            origin_lat=req.origin_lat,
            origin_lng=req.origin_lng,
            req_icu_beds=req.req_icu_beds,
            req_general_beds=req.req_general_beds,
            req_oxygen_units=req.req_oxygen_units,
            recommended_facility_id=req.recommended_facility_id,
            recommended_facility=rec_candidate,
            alternative_facilities=alternatives,
            reasoning_mode=req.reasoning_mode,
            fallback_reason=req.fallback_reason,
            matching_note=(
                "Deterministic structured matching (Step 4). Natural-language query is stored "
                "for audit; Gemini + LangGraph reasoning will be enabled in Step 5."
            ),
            explanation=req.explanation,
            status=req.status,
            reassessment_count=req.reassessment_count,
            reassessments=[ReassessmentHistoryOut.model_validate(r) for r in reassessments],
            execution_logs=[AgentExecutionLogOut.model_validate(l) for l in logs],
            created_at=req.created_at,
            updated_at=req.updated_at,
            data_notice=SIMULATION_NOTICE,
        )
