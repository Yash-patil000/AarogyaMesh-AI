"""Service layer for simulated requests, LangGraph agent matching, and reassessment."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.core.database import session_scope
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.core.logging import get_logger
from app.models import (
    AgentExecutionLog,
    FictionalFacility,
    ReassessmentHistory,
    ResourceRequest,
)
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
from app.services.agent.graph import LangGraphResourceAgent
from app.services.geo_service import haversine_km
from app.services.matching_service import DeterministicResourceMatcher, MatchDecision

logger = get_logger(__name__)


class RequestService:
    """Manages simulated requests, bounded LangGraph execution, and post-commit reassessment."""

    def __init__(
        self,
        agent: LangGraphResourceAgent | None = None,
        facility_repo: FacilityRepository | None = None,
        request_repo: RequestRepository | None = None,
        log_repo: ActivityLogRepository | None = None,
    ) -> None:
        self.agent = agent or LangGraphResourceAgent()
        self.deterministic_guard = DeterministicResourceMatcher()
        self.facility_repo = facility_repo or FacilityRepository()
        self.request_repo = request_repo or RequestRepository()
        self.log_repo = log_repo or ActivityLogRepository()

    def submit_request(
        self,
        session_factory: sessionmaker[Session],
        payload: ResourceRequestCreate,
    ) -> ResourceRequestOut:
        """Evaluate a simulated request via LangGraph (outside DB tx) and persist atomically."""
        with session_scope(session_factory) as read_session:
            facilities = self.facility_repo.get_all_with_resources(read_session)

        decision, meta = self.agent.evaluate(
            facilities=facilities,
            raw_query=payload.raw_query,
            origin_locality=payload.origin_locality,
            origin_lat=payload.origin_lat,
            origin_lng=payload.origin_lng,
            req_icu=payload.req_icu_beds,
            req_general=payload.req_general_beds,
            req_oxygen=payload.req_oxygen_units,
            max_radius_km=payload.max_radius_km,
            trigger_type="initial_request",
        )

        if meta.get("validation_errors"):
            raise ValidationDomainError("; ".join(meta["validation_errors"]))

        origin_locality = str(meta["origin_locality"])
        origin_lat = float(meta["origin_lat"])
        origin_lng = float(meta["origin_lng"])
        req_icu = int(meta["req_icu_beds"])
        req_general = int(meta["req_general_beds"])
        req_oxygen = int(meta["req_oxygen_units"])
        max_radius_km = float(meta["max_radius_km"])

        with session_scope(session_factory) as write_session:
            fresh_facilities = self.facility_repo.get_all_with_resources(write_session)
            decision = self._prevent_stale_decision(
                decision=decision,
                fresh_facilities=fresh_facilities,
                raw_query=payload.raw_query,
                origin_locality=origin_locality,
                origin_lat=origin_lat,
                origin_lng=origin_lng,
                req_icu=req_icu,
                req_general=req_general,
                req_oxygen=req_oxygen,
                max_radius_km=max_radius_km,
                trigger_type="initial_request",
            )

            req_entity = ResourceRequest(
                raw_query=payload.raw_query,
                origin_locality=origin_locality,
                origin_lat=origin_lat,
                origin_lng=origin_lng,
                req_icu_beds=req_icu,
                req_general_beds=req_general,
                req_oxygen_units=req_oxygen,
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
                    "origin_locality": origin_locality,
                    "req_icu_beds": req_icu,
                    "req_general_beds": req_general,
                    "req_oxygen_units": req_oxygen,
                    "reasoning_mode": decision.reasoning_mode,
                    "fallback_reason": decision.fallback_reason,
                    "prompt_injection_detected": bool(meta.get("prompt_injection_detected")),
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
        """Post-commit hook: run LangGraph reassessment outside DB locks after mutation commits."""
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
                if not self._facility_meets_request(
                    rec_fac,
                    req.req_icu_beds,
                    req.req_general_beds,
                    req.req_oxygen_units,
                ):
                    impacted.append(req)

        reassessed_ids: list[UUID] = []
        for req_snapshot in impacted:
            decision, _ = self.agent.evaluate(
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

                fresh_facilities = self.facility_repo.get_all_with_resources(write_session)
                fresh_map = {fac.id: fac for fac in fresh_facilities}

                current_rec = (
                    fresh_map.get(req_db.recommended_facility_id)
                    if req_db.recommended_facility_id
                    else None
                )
                if self._facility_meets_request(
                    current_rec,
                    req_db.req_icu_beds,
                    req_db.req_general_beds,
                    req_db.req_oxygen_units,
                ):
                    continue

                decision = self._prevent_stale_decision(
                    decision=decision,
                    fresh_facilities=fresh_facilities,
                    raw_query=req_db.raw_query,
                    origin_locality=req_db.origin_locality,
                    origin_lat=req_db.origin_lat,
                    origin_lng=req_db.origin_lng,
                    req_icu=req_db.req_icu_beds,
                    req_general=req_db.req_general_beds,
                    req_oxygen=req_db.req_oxygen_units,
                    max_radius_km=25.0,
                    trigger_type="autonomous_reassessment",
                )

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
                        f"Request {req_db.id} autonomously reassessed via {decision.reasoning_mode}: "
                        f"status={decision.status}."
                    ),
                    metadata_json={
                        "previous_facility_id": str(prev_fac_id) if prev_fac_id else None,
                        "new_facility_id": str(new_fac_id) if new_fac_id else None,
                        "reasoning_mode": decision.reasoning_mode,
                        "trigger_reason": trigger_reason,
                    },
                )
                reassessed_ids.append(req_db.id)

        if reassessed_ids:
            logger.info("Autonomously reassessed %d impacted request(s).", len(reassessed_ids))
        return reassessed_ids

    def _prevent_stale_decision(
        self,
        *,
        decision: MatchDecision,
        fresh_facilities: list[FictionalFacility],
        raw_query: str,
        origin_locality: str,
        origin_lat: float,
        origin_lng: float,
        req_icu: int,
        req_general: int,
        req_oxygen: int,
        max_radius_km: float,
        trigger_type: str,
    ) -> MatchDecision:
        """Revalidate selected facility against latest committed DB snapshot before saving."""
        if decision.recommended is None:
            return decision

        fresh_map = {fac.id: fac for fac in fresh_facilities}
        selected = fresh_map.get(decision.recommended.facility_id)
        if self._facility_meets_request(selected, req_icu, req_general, req_oxygen):
            return decision

        logger.warning(
            "Stale recommendation %s detected before commit; re-evaluating deterministically.",
            decision.recommended.facility_code,
        )
        return self.deterministic_guard.evaluate(
            facilities=fresh_facilities,
            raw_query=raw_query,
            origin_locality=origin_locality,
            origin_lat=origin_lat,
            origin_lng=origin_lng,
            req_icu=req_icu,
            req_general=req_general,
            req_oxygen=req_oxygen,
            max_radius_km=max_radius_km,
            trigger_type=trigger_type,
        )

    @staticmethod
    def _facility_meets_request(
        fac: FictionalFacility | None,
        req_icu: int,
        req_general: int,
        req_oxygen: int,
    ) -> bool:
        if fac is None or fac.synthetic_resource is None:
            return False
        res = fac.synthetic_resource
        return (
            res.operational_status != "depleted"
            and res.icu_beds_available >= req_icu
            and res.general_beds_available >= req_general
            and res.oxygen_units_available >= req_oxygen
        )

    @staticmethod
    def _to_schema(req: ResourceRequest, fac_map: dict[UUID, FictionalFacility]) -> ResourceRequestOut:
        rec_candidate: FacilityCandidateOut | None = None
        if req.recommended_facility_id and req.recommended_facility_id in fac_map:
            fac = fac_map[req.recommended_facility_id]
            res = fac.synthetic_resource
            if res is not None:
                rec_candidate = FacilityCandidateOut(
                    facility_id=fac.id,
                    facility_code=fac.facility_code,
                    name=fac.name,
                    locality=fac.locality,
                    facility_tier=fac.facility_tier,
                    operational_status=res.operational_status,
                    distance_km=haversine_km(
                        req.origin_lat,
                        req.origin_lng,
                        fac.latitude,
                        fac.longitude,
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

        matching_note = (
            "LangGraph + Google Gemini tool-assisted reasoning with deterministic eligibility validation."
            if req.reasoning_mode in {"gemini_langgraph", "gemini"}
            else "Deterministic fallback execution (explicitly labeled; not AI-generated reasoning)."
        )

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
            matching_note=matching_note,
            explanation=req.explanation,
            status=req.status,
            reassessment_count=req.reassessment_count,
            reassessments=[ReassessmentHistoryOut.model_validate(r) for r in reassessments],
            execution_logs=[AgentExecutionLogOut.model_validate(l) for l in logs],
            created_at=req.created_at,
            updated_at=req.updated_at,
            data_notice=SIMULATION_NOTICE,
        )
