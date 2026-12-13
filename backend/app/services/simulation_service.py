"""Synthetic resource simulation engine with post-commit reassessment hooks."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import session_scope
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models import FictionalFacility, ResourceRequest, SyntheticResource
from app.repositories.facility_repository import FacilityRepository
from app.repositories.log_repository import ActivityLogRepository
from app.repositories.request_repository import RequestRepository
from app.schemas.common import DISTANCE_METHOD_NOTE, SIMULATION_NOTICE
from app.schemas.facility import (
    FacilityDirectoryOut,
    FacilityOut,
    ResourceTotalsOut,
    SyntheticResourceOut,
)
from app.schemas.simulation import (
    FacilityResourceUpdate,
    ScenarioResultResponse,
    ScenarioTriggerRequest,
    SimulationMutationResponse,
    SimulationResetResponse,
)
from app.services.request_service import RequestService

RESET_BEHAVIOR_DOC = (
    "Restores all 14 fictional facilities' synthetic ICU beds, general beds, and oxygen units "
    "to their seeded baseline values and recalculates operational_status. Existing simulated "
    "requests, reassessment_history, and activity_logs are preserved for audit traceability."
)


def recalculate_operational_status(
    *,
    icu_avail: int,
    icu_total: int,
    gen_avail: int,
    gen_total: int,
    oxy_avail: int,
    oxy_total: int,
) -> str:
    """Derive synthetic operational_status consistently with Step 2 generator rules."""
    if icu_avail == 0 and gen_avail == 0 and oxy_avail == 0:
        return "depleted"

    icu_ratio = icu_avail / icu_total if icu_total > 0 else 0.0
    gen_ratio = gen_avail / gen_total if gen_total > 0 else 0.0
    oxy_ratio = oxy_avail / oxy_total if oxy_total > 0 else 0.0
    min_ratio = min(icu_ratio, gen_ratio, oxy_ratio)

    if icu_avail == 0 or oxy_avail <= 2 or min_ratio < 0.25:
        return "strained"
    return "operational"


def facility_to_schema(fac: FictionalFacility, distance_km: float | None = None) -> FacilityOut:
    """Convert ORM FictionalFacility + SyntheticResource into separated FacilityOut."""
    assert fac.synthetic_resource is not None
    return FacilityOut(
        id=fac.id,
        directory=FacilityDirectoryOut.model_validate(fac),
        resources=SyntheticResourceOut.model_validate(fac.synthetic_resource),
        distance_km=distance_km,
        distance_note=DISTANCE_METHOD_NOTE,
        data_notice=SIMULATION_NOTICE,
    )


class SimulationService:
    """Handles synthetic resource updates, demo scenarios, and baseline reset."""

    def __init__(
        self,
        facility_repo: FacilityRepository | None = None,
        request_repo: RequestRepository | None = None,
        log_repo: ActivityLogRepository | None = None,
        request_service: RequestService | None = None,
    ) -> None:
        self.facility_repo = facility_repo or FacilityRepository()
        self.request_repo = request_repo or RequestRepository()
        self.log_repo = log_repo or ActivityLogRepository()
        self.request_service = request_service or RequestService()

    def update_facility_resources(
        self,
        session_factory: sessionmaker[Session],
        facility_id: UUID,
        payload: FacilityResourceUpdate,
    ) -> SimulationMutationResponse:
        """Update a facility's synthetic resources, commit, then trigger reassessment."""
        with session_scope(session_factory) as session:
            fac = self.facility_repo.get_by_id(session, facility_id)
            if fac is None or fac.synthetic_resource is None:
                raise NotFoundError("Facility", facility_id)

            res = fac.synthetic_resource
            new_icu = (
                payload.icu_beds_available
                if payload.icu_beds_available is not None
                else res.icu_beds_available
            )
            new_gen = (
                payload.general_beds_available
                if payload.general_beds_available is not None
                else res.general_beds_available
            )
            new_oxy = (
                payload.oxygen_units_available
                if payload.oxygen_units_available is not None
                else res.oxygen_units_available
            )

            # Explicit status="depleted" with no numeric counts zeroes out availability safely
            if (
                payload.operational_status == "depleted"
                and payload.icu_beds_available is None
                and payload.general_beds_available is None
                and payload.oxygen_units_available is None
            ):
                new_icu = 0
                new_gen = 0
                new_oxy = 0

            self._validate_bounds(res, new_icu, new_gen, new_oxy, payload.operational_status)

            res.icu_beds_available = new_icu
            res.general_beds_available = new_gen
            res.oxygen_units_available = new_oxy
            res.operational_status = (
                payload.operational_status
                if payload.operational_status is not None
                else recalculate_operational_status(
                    icu_avail=new_icu,
                    icu_total=res.icu_beds_total,
                    gen_avail=new_gen,
                    gen_total=res.general_beds_total,
                    oxy_avail=new_oxy,
                    oxy_total=res.oxygen_units_total,
                )
            )

            self.log_repo.add_log(
                session,
                event_type="simulation_resource_updated",
                severity="warning" if res.operational_status != "operational" else "info",
                facility_id=fac.id,
                message=(
                    f"Simulated availability updated for {fac.name}: "
                    f"ICU={new_icu}/{res.icu_beds_total}, General={new_gen}/{res.general_beds_total}, "
                    f"Oxygen={new_oxy}/{res.oxygen_units_total}, status={res.operational_status}."
                ),
                metadata_json={"reason": payload.reason},
            )
            session.flush()
            session.refresh(res)
            updated_schema = facility_to_schema(fac)

        # Transaction committed & closed: now run post-commit reassessment hook
        reassessed_ids = self.request_service.reevaluate_affected_requests(
            session_factory,
            trigger_facility_ids=[facility_id],
            trigger_reason=payload.reason,
        )

        return SimulationMutationResponse(
            facility=updated_schema,
            reassessment_triggered=len(reassessed_ids) > 0,
            reassessed_requests_count=len(reassessed_ids),
            reassessed_request_ids=reassessed_ids,
            message=(
                f"Updated synthetic availability for {updated_schema.directory.facility_code}. "
                f"Reassessed {len(reassessed_ids)} affected request(s)."
            ),
        )

    def trigger_scenario(
        self,
        session_factory: sessionmaker[Session],
        scenario_name: str,
        payload: ScenarioTriggerRequest | None = None,
    ) -> ScenarioResultResponse:
        """Execute a named synthetic simulation scenario, commit, then reassess requests."""
        normalized = scenario_name.strip().lower()
        supported = {
            "depletion",
            "deplete_recommended",
            "deplete_facility",
            "demand_surge",
            "surge",
            "resource_recovery",
            "recovery",
        }
        if normalized not in supported:
            raise NotFoundError("SimulationScenario", scenario_name)

        req_payload = payload or ScenarioTriggerRequest()
        affected_ids: list[UUID] = []
        affected_schemas: list[FacilityOut] = []

        with session_scope(session_factory) as session:
            facilities = self.facility_repo.get_all_with_resources(session)

            if normalized in {"depletion", "deplete_recommended", "deplete_facility"}:
                target = self._pick_depletion_target(session, facilities, req_payload.facility_id)
                res = target.synthetic_resource
                assert res is not None
                res.icu_beds_available = 0
                res.general_beds_available = 0
                res.oxygen_units_available = 0
                res.operational_status = "depleted"
                affected_ids.append(target.id)
                session.flush()
                session.refresh(res)
                affected_schemas.append(facility_to_schema(target))
                scenario_msg = f"Depletion scenario applied to {target.name}."

            elif normalized in {"demand_surge", "surge"}:
                operational_facs = [
                    f
                    for f in facilities
                    if f.synthetic_resource and f.synthetic_resource.operational_status != "depleted"
                ]
                operational_facs.sort(
                    key=lambda f: f.synthetic_resource.icu_beds_available,  # type: ignore[union-attr]
                    reverse=True,
                )
                targets = operational_facs[:4]
                for fac in targets:
                    res = fac.synthetic_resource
                    assert res is not None
                    res.icu_beds_available = max(0, int(res.icu_beds_available * 0.25))
                    res.general_beds_available = max(0, int(res.general_beds_available * 0.35))
                    res.oxygen_units_available = max(0, int(res.oxygen_units_available * 0.30))
                    res.operational_status = recalculate_operational_status(
                        icu_avail=res.icu_beds_available,
                        icu_total=res.icu_beds_total,
                        gen_avail=res.general_beds_available,
                        gen_total=res.general_beds_total,
                        oxy_avail=res.oxygen_units_available,
                        oxy_total=res.oxygen_units_total,
                    )
                    affected_ids.append(fac.id)
                    session.flush()
                    session.refresh(res)
                    affected_schemas.append(facility_to_schema(fac))
                scenario_msg = (
                    f"Simulated demand surge reduced capacity across {len(targets)} high-load facilities."
                )

            else:  # resource_recovery / recovery
                strained_or_depleted = [
                    f
                    for f in facilities
                    if f.synthetic_resource and f.synthetic_resource.operational_status != "operational"
                ]
                targets = strained_or_depleted or facilities[:3]
                for fac in targets:
                    res = fac.synthetic_resource
                    assert res is not None
                    res.icu_beds_available = max(
                        res.icu_beds_available,
                        min(res.icu_beds_total, max(res.baseline_icu_available, res.icu_beds_total // 2)),
                    )
                    res.general_beds_available = max(
                        res.general_beds_available,
                        min(res.general_beds_total, max(res.baseline_general_available, res.general_beds_total // 2)),
                    )
                    res.oxygen_units_available = max(
                        res.oxygen_units_available,
                        min(res.oxygen_units_total, max(res.baseline_oxygen_available, res.oxygen_units_total // 2)),
                    )
                    res.operational_status = recalculate_operational_status(
                        icu_avail=res.icu_beds_available,
                        icu_total=res.icu_beds_total,
                        gen_avail=res.general_beds_available,
                        gen_total=res.general_beds_total,
                        oxy_avail=res.oxygen_units_available,
                        oxy_total=res.oxygen_units_total,
                    )
                    affected_ids.append(fac.id)
                    session.flush()
                    session.refresh(res)
                    affected_schemas.append(facility_to_schema(fac))
                scenario_msg = (
                    f"Resource recovery scenario replenished {len(targets)} fictional facilities."
                )

            self.log_repo.add_log(
                session,
                event_type=f"scenario_{normalized}",
                severity="warning" if "surge" in normalized or "deplet" in normalized else "info",
                facility_id=affected_ids[0] if len(affected_ids) == 1 else None,
                message=scenario_msg,
                metadata_json={
                    "scenario_name": scenario_name,
                    "affected_facility_ids": [str(fid) for fid in affected_ids],
                    "notes": req_payload.notes,
                },
            )

        reassessed_ids = self.request_service.reevaluate_affected_requests(
            session_factory,
            trigger_facility_ids=affected_ids,
            trigger_reason=f"Simulation scenario '{scenario_name}'",
        )

        return ScenarioResultResponse(
            scenario_name=scenario_name,
            affected_facilities_count=len(affected_schemas),
            affected_facilities=affected_schemas,
            reassessment_triggered=len(reassessed_ids) > 0,
            reassessed_requests_count=len(reassessed_ids),
            reassessed_request_ids=reassessed_ids,
            message=scenario_msg,
        )

    def reset_simulation(
        self,
        session_factory: sessionmaker[Session],
    ) -> SimulationResetResponse:
        """Restore all facilities to baseline synthetic availability while preserving audit logs."""
        with session_scope(session_factory) as session:
            facilities = self.facility_repo.get_all_with_resources(session)
            restored = 0
            for fac in facilities:
                res = fac.synthetic_resource
                if res is None:
                    continue
                res.icu_beds_available = res.baseline_icu_available
                res.general_beds_available = res.baseline_general_available
                res.oxygen_units_available = res.baseline_oxygen_available
                res.operational_status = recalculate_operational_status(
                    icu_avail=res.icu_beds_available,
                    icu_total=res.icu_beds_total,
                    gen_avail=res.general_beds_available,
                    gen_total=res.general_beds_total,
                    oxy_avail=res.oxygen_units_available,
                    oxy_total=res.oxygen_units_total,
                )
                restored += 1

            requests_preserved = int(
                session.scalar(select(func.count()).select_from(ResourceRequest)) or 0
            )
            self.log_repo.add_log(
                session,
                event_type="simulation_reset",
                severity="info",
                message=(
                    f"Simulation reset restored {restored} fictional facilities to seeded baseline. "
                    f"Preserved {requests_preserved} historical request record(s)."
                ),
                metadata_json={"facilities_restored": restored},
            )
            session.flush()
            agg = self.facility_repo.get_dashboard_aggregates(session)

        return SimulationResetResponse(
            facilities_restored=restored,
            requests_preserved=requests_preserved,
            reset_behavior=RESET_BEHAVIOR_DOC,
            totals=ResourceTotalsOut(**agg["totals"]),
            message=f"Reset complete: {restored} facilities restored to baseline synthetic counts.",
        )

    @staticmethod
    def _validate_bounds(
        res: SyntheticResource,
        new_icu: int,
        new_gen: int,
        new_oxy: int,
        explicit_status: str | None,
    ) -> None:
        if new_icu < 0 or new_icu > res.icu_beds_total:
            raise ValidationDomainError(
                f"icu_beds_available ({new_icu}) must be between 0 and {res.icu_beds_total}."
            )
        if new_gen < 0 or new_gen > res.general_beds_total:
            raise ValidationDomainError(
                f"general_beds_available ({new_gen}) must be between 0 and {res.general_beds_total}."
            )
        if new_oxy < 0 or new_oxy > res.oxygen_units_total:
            raise ValidationDomainError(
                f"oxygen_units_available ({new_oxy}) must be between 0 and {res.oxygen_units_total}."
            )
        if explicit_status == "depleted" and (new_icu > 0 or new_gen > 0 or new_oxy > 0):
            raise ValidationDomainError(
                "A depleted facility cannot retain > 0 available beds or oxygen units."
            )

    def _pick_depletion_target(
        self,
        session: Session,
        facilities: list[FictionalFacility],
        explicit_id: UUID | None,
    ) -> FictionalFacility:
        if explicit_id is not None:
            for fac in facilities:
                if fac.id == explicit_id:
                    return fac
            raise NotFoundError("Facility", explicit_id)

        active_reqs = self.request_repo.list_active_requests(session)
        for req in reversed(active_reqs):
            if req.recommended_facility_id is not None:
                for fac in facilities:
                    if (
                        fac.id == req.recommended_facility_id
                        and fac.synthetic_resource
                        and fac.synthetic_resource.operational_status != "depleted"
                    ):
                        return fac

        operational = [
            f
            for f in facilities
            if f.synthetic_resource and f.synthetic_resource.operational_status != "depleted"
        ]
        if not operational:
            raise ValidationDomainError("All facilities are already depleted.")
        return operational[0]
