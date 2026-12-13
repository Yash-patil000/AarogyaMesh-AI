"""Controlled read-only LangChain/LangGraph tools over committed facility snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.tools import tool

from app.models import FictionalFacility
from app.services.geo_service import (
    haversine_km,
    is_known_locality,
    list_supported_localities,
    resolve_origin_coordinates,
)


def serialize_facility_snapshot(facilities: list[FictionalFacility]) -> list[dict[str, Any]]:
    """Convert committed ORM entities into immutable read-only tool dictionaries."""
    snapshot: list[dict[str, Any]] = []
    for fac in facilities:
        res = fac.synthetic_resource
        if res is None:
            continue
        snapshot.append(
            {
                "facility_id": str(fac.id),
                "facility_code": fac.facility_code,
                "name": fac.name,
                "locality": fac.locality,
                "district_normalized": fac.district_normalized,
                "latitude": float(fac.latitude),
                "longitude": float(fac.longitude),
                "facility_tier": fac.facility_tier,
                "verification_status": fac.verification_status,
                "is_fictional": bool(fac.is_fictional),
                "icu_beds_total": int(res.icu_beds_total),
                "icu_beds_available": int(res.icu_beds_available),
                "general_beds_total": int(res.general_beds_total),
                "general_beds_available": int(res.general_beds_available),
                "oxygen_units_total": int(res.oxygen_units_total),
                "oxygen_units_available": int(res.oxygen_units_available),
                "operational_status": str(res.operational_status),
                "is_synthetic": bool(res.is_synthetic),
            }
        )
    return snapshot


@dataclass
class AgentToolKit:
    """Bundle of read-only tools bound to a specific committed database snapshot."""

    query_fictional_facilities: Any
    get_synthetic_resource_availability: Any
    resolve_supported_locality: Any
    calculate_haversine_distance_km: Any
    evaluate_facility_eligibility: Any
    rank_eligible_facilities: Any
    get_eligible_alternatives: Any

    def as_list(self) -> list[Any]:
        return [
            self.query_fictional_facilities,
            self.get_synthetic_resource_availability,
            self.resolve_supported_locality,
            self.calculate_haversine_distance_km,
            self.evaluate_facility_eligibility,
            self.rank_eligible_facilities,
            self.get_eligible_alternatives,
        ]


def build_agent_toolkit(facilities_snapshot: list[dict[str, Any]]) -> AgentToolKit:
    """Create isolated, read-only @tool instances bound to facilities_snapshot."""
    by_code = {item["facility_code"]: item for item in facilities_snapshot}

    @tool
    def query_fictional_facilities() -> list[dict[str, Any]]:
        """Query fictional Chhatrapati Sambhajinagar healthcare facility directory records."""
        return [
            {
                "facility_id": f["facility_id"],
                "facility_code": f["facility_code"],
                "name": f["name"],
                "locality": f["locality"],
                "latitude": f["latitude"],
                "longitude": f["longitude"],
                "facility_tier": f["facility_tier"],
                "is_fictional": f["is_fictional"],
            }
            for f in facilities_snapshot
        ]

    @tool
    def get_synthetic_resource_availability(
        facility_code: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve current synthetic ICU, general bed, and oxygen availability."""
        items = (
            [by_code[facility_code]]
            if facility_code and facility_code in by_code
            else facilities_snapshot
        )
        return [
            {
                "facility_code": f["facility_code"],
                "icu_beds_total": f["icu_beds_total"],
                "icu_beds_available": f["icu_beds_available"],
                "general_beds_total": f["general_beds_total"],
                "general_beds_available": f["general_beds_available"],
                "oxygen_units_total": f["oxygen_units_total"],
                "oxygen_units_available": f["oxygen_units_available"],
                "operational_status": f["operational_status"],
                "is_synthetic": f["is_synthetic"],
            }
            for f in items
        ]

    @tool
    def resolve_supported_locality(locality_name: str) -> dict[str, Any]:
        """Resolve a Chhatrapati Sambhajinagar locality name to WGS84 coordinates."""
        known = is_known_locality(locality_name)
        lat, lng = resolve_origin_coordinates(locality_name)
        return {
            "requested_locality": locality_name,
            "is_supported": known,
            "latitude": lat,
            "longitude": lng,
            "supported_localities": list_supported_localities(),
        }

    @tool
    def calculate_haversine_distance_km(
        origin_lat: float,
        origin_lng: float,
        target_lat: float,
        target_lng: float,
    ) -> dict[str, Any]:
        """Calculate straight-line Haversine distance in km (not road travel distance)."""
        return {
            "distance_km": haversine_km(origin_lat, origin_lng, target_lat, target_lng),
            "distance_method": (
                "Straight-line Haversine estimate in kilometers (not road travel distance)."
            ),
        }

    @tool
    def evaluate_facility_eligibility(
        req_icu: int,
        req_general: int,
        req_oxygen: int,
        origin_lat: float,
        origin_lng: float,
        max_radius_km: float,
    ) -> dict[str, Any]:
        """Deterministically evaluate hard capacity, operational status, and radius rules."""
        eligible: list[dict[str, Any]] = []
        excluded = {"depleted": 0, "insufficient_capacity": 0, "outside_radius": 0}

        for fac in facilities_snapshot:
            dist_km = haversine_km(
                origin_lat, origin_lng, fac["latitude"], fac["longitude"]
            )
            if fac["operational_status"] == "depleted":
                excluded["depleted"] += 1
                continue
            if (
                fac["icu_beds_available"] < req_icu
                or fac["general_beds_available"] < req_general
                or fac["oxygen_units_available"] < req_oxygen
            ):
                excluded["insufficient_capacity"] += 1
                continue
            if dist_km > max_radius_km:
                excluded["outside_radius"] += 1
                continue

            eligible.append({**fac, "distance_km": dist_km})

        return {"eligible": eligible, "excluded_breakdown": excluded}

    @tool
    def rank_eligible_facilities(
        eligible_facility_codes: list[str],
        req_icu: int,
        req_general: int,
        req_oxygen: int,
        origin_lat: float,
        origin_lng: float,
        max_radius_km: float,
    ) -> list[dict[str, Any]]:
        """Score and rank eligible fictional facilities reproducibly."""
        ranked: list[dict[str, Any]] = []
        for code in eligible_facility_codes:
            fac = by_code.get(code)
            if fac is None:
                continue
            dist_km = haversine_km(
                origin_lat, origin_lng, fac["latitude"], fac["longitude"]
            )
            proximity_score = max(0.0, 1.0 - (dist_km / max_radius_km))
            icu_headroom = (
                (fac["icu_beds_available"] - req_icu) / max(1, fac["icu_beds_total"])
                if req_icu > 0
                else (fac["icu_beds_available"] / max(1, fac["icu_beds_total"]))
            )
            gen_headroom = (
                (fac["general_beds_available"] - req_general)
                / max(1, fac["general_beds_total"])
                if req_general > 0
                else (fac["general_beds_available"] / max(1, fac["general_beds_total"]))
            )
            oxy_headroom = (
                (fac["oxygen_units_available"] - req_oxygen)
                / max(1, fac["oxygen_units_total"])
                if req_oxygen > 0
                else (fac["oxygen_units_available"] / max(1, fac["oxygen_units_total"]))
            )
            capacity_score = (icu_headroom + gen_headroom + oxy_headroom) / 3.0
            status_score = 1.0 if fac["operational_status"] == "operational" else 0.65
            composite_score = round(
                (0.45 * proximity_score) + (0.35 * capacity_score) + (0.20 * status_score),
                4,
            )
            ranked.append(
                {
                    "facility_id": fac["facility_id"],
                    "facility_code": fac["facility_code"],
                    "name": fac["name"],
                    "locality": fac["locality"],
                    "facility_tier": fac["facility_tier"],
                    "operational_status": fac["operational_status"],
                    "distance_km": dist_km,
                    "distance_method": (
                        "Straight-line Haversine estimate in kilometers (not road travel distance)."
                    ),
                    "score": composite_score,
                    "icu_beds_available": fac["icu_beds_available"],
                    "general_beds_available": fac["general_beds_available"],
                    "oxygen_units_available": fac["oxygen_units_available"],
                    "is_fictional": True,
                    "is_synthetic": True,
                }
            )

        ranked.sort(key=lambda c: (-c["score"], c["distance_km"], c["facility_code"]))
        return ranked

    @tool
    def get_eligible_alternatives(
        ranked_facility_codes: list[str], top_n: int = 3
    ) -> list[dict[str, Any]]:
        """Retrieve runner-up eligible alternative facility summaries."""
        if len(ranked_facility_codes) <= 1:
            return []
        result = []
        for code in ranked_facility_codes[1 : 1 + top_n]:
            fac = by_code.get(code)
            if fac:
                result.append(
                    {
                        "facility_code": fac["facility_code"],
                        "name": fac["name"],
                        "locality": fac["locality"],
                        "operational_status": fac["operational_status"],
                    }
                )
        return result

    return AgentToolKit(
        query_fictional_facilities=query_fictional_facilities,
        get_synthetic_resource_availability=get_synthetic_resource_availability,
        resolve_supported_locality=resolve_supported_locality,
        calculate_haversine_distance_km=calculate_haversine_distance_km,
        evaluate_facility_eligibility=evaluate_facility_eligibility,
        rank_eligible_facilities=rank_eligible_facilities,
        get_eligible_alternatives=get_eligible_alternatives,
    )
