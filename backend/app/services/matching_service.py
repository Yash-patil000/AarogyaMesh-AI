"""Deterministic resource matching and pluggable interface for Step 5 AI integration."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any, Protocol
from uuid import UUID

from app.models import FictionalFacility
from app.services.geo_service import haversine_km

STEP4_FALLBACK_REASON = (
    "Step 4 deterministic rule-based matching active; Gemini and LangGraph "
    "reasoning will be integrated in Step 5."
)


@dataclass(frozen=True)
class RankedCandidate:
    """Scored eligible fictional facility candidate."""

    facility_id: UUID
    facility_code: str
    name: str
    locality: str
    facility_tier: str
    operational_status: str
    distance_km: float
    score: float
    icu_beds_available: int
    general_beds_available: int
    oxygen_units_available: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "facility_id": str(self.facility_id),
            "facility_code": self.facility_code,
            "name": self.name,
            "locality": self.locality,
            "facility_tier": self.facility_tier,
            "operational_status": self.operational_status,
            "distance_km": self.distance_km,
            "distance_method": (
                "Straight-line Haversine estimate in kilometers (not road travel distance)."
            ),
            "score": self.score,
            "icu_beds_available": self.icu_beds_available,
            "general_beds_available": self.general_beds_available,
            "oxygen_units_available": self.oxygen_units_available,
            "is_fictional": True,
            "is_synthetic": True,
        }


@dataclass(frozen=True)
class MatchTraceStep:
    """Single deterministic or AI execution step for audit timeline logging."""

    step_name: str
    tool_name: str | None
    step_input: dict[str, Any]
    step_output: dict[str, Any]
    reasoning_mode: str
    duration_ms: int


@dataclass(frozen=True)
class MatchDecision:
    """Normalized recommendation output shared by Step 4 deterministic and Step 5 AI matchers."""

    recommended: RankedCandidate | None
    alternatives: list[RankedCandidate]
    reasoning_mode: str
    fallback_reason: str | None
    matching_note: str
    explanation: str
    status: str
    trace_steps: list[MatchTraceStep]


class ResourceMatcherInterface(Protocol):
    """Service contract enabling Step 5 LangGraph + Gemini replacement without API churn."""

    def evaluate(
        self,
        *,
        facilities: list[FictionalFacility],
        raw_query: str,
        origin_locality: str,
        origin_lat: float,
        origin_lng: float,
        req_icu: int,
        req_general: int,
        req_oxygen: int,
        max_radius_km: float,
        trigger_type: str = "initial_request",
    ) -> MatchDecision:
        ...


class DeterministicResourceMatcher:
    """Transparent deterministic resource matcher using eligibility checks + distance/capacity scoring."""

    def evaluate(
        self,
        *,
        facilities: list[FictionalFacility],
        raw_query: str,
        origin_locality: str,
        origin_lat: float,
        origin_lng: float,
        req_icu: int,
        req_general: int,
        req_oxygen: int,
        max_radius_km: float,
        trigger_type: str = "initial_request",
    ) -> MatchDecision:
        mode = "deterministic_fallback"
        steps: list[MatchTraceStep] = []

        # Step 1: Deterministic eligibility filtering + straight-line Haversine distance
        t0 = time.perf_counter()
        eligible: list[tuple[FictionalFacility, float]] = []
        excluded_reasons: dict[str, int] = {
            "depleted": 0,
            "insufficient_capacity": 0,
            "outside_radius": 0,
        }

        for fac in facilities:
            res = fac.synthetic_resource
            if res is None:
                continue
            dist_km = haversine_km(origin_lat, origin_lng, fac.latitude, fac.longitude)
            if res.operational_status == "depleted":
                excluded_reasons["depleted"] += 1
                continue
            if (
                res.icu_beds_available < req_icu
                or res.general_beds_available < req_general
                or res.oxygen_units_available < req_oxygen
            ):
                excluded_reasons["insufficient_capacity"] += 1
                continue
            if dist_km > max_radius_km:
                excluded_reasons["outside_radius"] += 1
                continue
            eligible.append((fac, dist_km))

        t1 = time.perf_counter()
        steps.append(
            MatchTraceStep(
                step_name="deterministic_eligibility_filter",
                tool_name="facility_eligibility_and_haversine",
                step_input={
                    "origin_locality": origin_locality,
                    "req_icu_beds": req_icu,
                    "req_general_beds": req_general,
                    "req_oxygen_units": req_oxygen,
                    "max_radius_km": max_radius_km,
                    "evaluated_facilities": len(facilities),
                },
                step_output={
                    "eligible_count": len(eligible),
                    "excluded_breakdown": excluded_reasons,
                },
                reasoning_mode=mode,
                duration_ms=max(1, int((t1 - t0) * 1000)),
            )
        )

        # Step 2: Weighted ranking by straight-line proximity, capacity headroom, and status
        t2 = time.perf_counter()
        ranked: list[RankedCandidate] = []
        for fac, dist_km in eligible:
            res = fac.synthetic_resource
            assert res is not None
            proximity_score = max(0.0, 1.0 - (dist_km / max_radius_km))

            icu_headroom = (
                (res.icu_beds_available - req_icu) / max(1, res.icu_beds_total)
                if req_icu > 0
                else (res.icu_beds_available / max(1, res.icu_beds_total))
            )
            gen_headroom = (
                (res.general_beds_available - req_general) / max(1, res.general_beds_total)
                if req_general > 0
                else (res.general_beds_available / max(1, res.general_beds_total))
            )
            oxy_headroom = (
                (res.oxygen_units_available - req_oxygen) / max(1, res.oxygen_units_total)
                if req_oxygen > 0
                else (res.oxygen_units_available / max(1, res.oxygen_units_total))
            )
            capacity_score = (icu_headroom + gen_headroom + oxy_headroom) / 3.0
            status_score = 1.0 if res.operational_status == "operational" else 0.65

            composite_score = round(
                (0.45 * proximity_score) + (0.35 * capacity_score) + (0.20 * status_score),
                4,
            )
            ranked.append(
                RankedCandidate(
                    facility_id=fac.id,
                    facility_code=fac.facility_code,
                    name=fac.name,
                    locality=fac.locality,
                    facility_tier=fac.facility_tier,
                    operational_status=res.operational_status,
                    distance_km=dist_km,
                    score=composite_score,
                    icu_beds_available=res.icu_beds_available,
                    general_beds_available=res.general_beds_available,
                    oxygen_units_available=res.oxygen_units_available,
                )
            )

        ranked.sort(key=lambda c: (-c.score, c.distance_km, c.facility_code))
        t3 = time.perf_counter()

        recommended = ranked[0] if ranked else None
        alternatives = ranked[1:4] if len(ranked) > 1 else []

        steps.append(
            MatchTraceStep(
                step_name="deterministic_candidate_ranking",
                tool_name="weighted_distance_capacity_ranker",
                step_input={"eligible_count": len(ranked)},
                step_output={
                    "recommended_facility_code": (
                        recommended.facility_code if recommended else None
                    ),
                    "alternative_codes": [alt.facility_code for alt in alternatives],
                },
                reasoning_mode=mode,
                duration_ms=max(1, int((t3 - t2) * 1000)),
            )
        )

        if recommended is not None:
            status = (
                "reassessed"
                if trigger_type == "autonomous_reassessment"
                else "active"
            )
            explanation = (
                f"Deterministic matching selected {recommended.name} ({recommended.locality}) "
                f"at {recommended.distance_km} km straight-line Haversine distance from {origin_locality}. "
                f"Synthetic availability satisfies requested resources "
                f"(ICU: {recommended.icu_beds_available}, General: {recommended.general_beds_available}, "
                f"Oxygen: {recommended.oxygen_units_available}; status: {recommended.operational_status}). "
                f"{len(alternatives)} eligible alternative fictional facilities ranked."
            )
        else:
            status = "unfulfilled"
            explanation = (
                f"No eligible fictional facilities found within {max_radius_km} km straight-line distance "
                f"of {origin_locality} satisfying ICU >= {req_icu}, General >= {req_general}, "
                f"Oxygen >= {req_oxygen}. Exclusion summary: {excluded_reasons}."
            )

        return MatchDecision(
            recommended=recommended,
            alternatives=alternatives,
            reasoning_mode=mode,
            fallback_reason=STEP4_FALLBACK_REASON,
            matching_note=(
                "Deterministic structured matching (Step 4). Natural-language input is stored "
                "for audit; Gemini + LangGraph interpretation is planned for Step 5."
            ),
            explanation=explanation,
            status=status,
            trace_steps=steps,
        )
