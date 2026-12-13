"""Bounded LangGraph StateGraph workflow orchestrating AarogyaMesh AI matching."""

from __future__ import annotations

import time
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.core.config import Settings, get_settings
from app.models import FictionalFacility
from app.services.agent.fallback import (
    build_deterministic_explanation,
    detect_prompt_injection,
    parse_natural_language_deterministic,
)
from app.services.agent.gemini_client import (
    GeminiAgentClient,
    GeminiUnavailableError,
)
from app.services.agent.state import AgentState
from app.services.agent.tools import (
    build_agent_toolkit,
    serialize_facility_snapshot,
)
from app.services.geo_service import is_known_locality
from app.services.matching_service import (
    MatchDecision,
    MatchTraceStep,
    RankedCandidate,
)

CLINICAL_CLAIM_PHRASES = (
    "diagnos",
    "prescrib",
    "medical advice",
    "clinical triage",
    "admit patient immediately",
    "call 108",
)


def _append_trace(
    state: AgentState,
    *,
    step_name: str,
    tool_name: str | None,
    step_input: dict[str, Any],
    step_output: dict[str, Any],
    reasoning_mode: str,
    start_ts: float,
) -> list[dict[str, Any]]:
    duration_ms = max(1, int((time.perf_counter() - start_ts) * 1000))
    traces = list(state.get("trace_steps") or [])
    traces.append(
        {
            "step_name": step_name,
            "tool_name": tool_name,
            "step_input": step_input,
            "step_output": step_output,
            "reasoning_mode": reasoning_mode,
            "duration_ms": duration_ms,
        }
    )
    return traces


class LangGraphResourceAgent:
    """Bounded 10-node LangGraph workflow combining Gemini tool calling with deterministic validation."""

    def __init__(
        self,
        gemini_client: GeminiAgentClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.gemini_client = gemini_client or GeminiAgentClient(self.settings)

    def evaluate(
        self,
        *,
        facilities: list[FictionalFacility],
        raw_query: str,
        origin_locality: str | None,
        origin_lat: float | None,
        origin_lng: float | None,
        req_icu: int | None,
        req_general: int | None,
        req_oxygen: int | None,
        max_radius_km: float | None,
        trigger_type: str = "initial_request",
    ) -> tuple[MatchDecision, dict[str, Any]]:
        """Execute bounded LangGraph StateGraph and return validated MatchDecision + metadata."""
        snapshot = serialize_facility_snapshot(facilities)
        toolkit = build_agent_toolkit(snapshot)
        graph = self._compile_graph(toolkit)

        initial_state: AgentState = {
            "raw_query": raw_query,
            "trigger_type": trigger_type,
            "explicit_origin_locality": origin_locality,
            "explicit_origin_lat": origin_lat,
            "explicit_origin_lng": origin_lng,
            "explicit_req_icu": req_icu,
            "explicit_req_general": req_general,
            "explicit_req_oxygen": req_oxygen,
            "explicit_max_radius_km": max_radius_km,
            "facilities_snapshot": snapshot,
            "validation_errors": [],
            "ambiguities": [],
            "prompt_injection_detected": detect_prompt_injection(raw_query),
            "gemini_used_for_parse": False,
            "gemini_used_for_explain": False,
            "reasoning_mode": "deterministic_fallback",
            "fallback_reason": None,
            "step_count": 0,
            "max_steps": max(10, self.settings.agent_max_steps + 6),
            "trace_steps": [],
        }

        final_state = graph.invoke(
            initial_state,
            config={"recursion_limit": 20},
        )

        # Convert state into MatchDecision contract
        rec_raw = final_state.get("recommended")
        recommended = (
            RankedCandidate(
                facility_id=rec_raw["facility_id"],  # type: ignore[arg-type]
                facility_code=rec_raw["facility_code"],
                name=rec_raw["name"],
                locality=rec_raw["locality"],
                facility_tier=rec_raw["facility_tier"],
                operational_status=rec_raw["operational_status"],
                distance_km=rec_raw["distance_km"],
                score=rec_raw["score"],
                icu_beds_available=rec_raw["icu_beds_available"],
                general_beds_available=rec_raw["general_beds_available"],
                oxygen_units_available=rec_raw["oxygen_units_available"],
            )
            if rec_raw
            else None
        )
        # Ensure UUID type on facility_id
        if recommended is not None:
            from uuid import UUID

            recommended = RankedCandidate(
                facility_id=UUID(str(recommended.facility_id)),
                facility_code=recommended.facility_code,
                name=recommended.name,
                locality=recommended.locality,
                facility_tier=recommended.facility_tier,
                operational_status=recommended.operational_status,
                distance_km=recommended.distance_km,
                score=recommended.score,
                icu_beds_available=recommended.icu_beds_available,
                general_beds_available=recommended.general_beds_available,
                oxygen_units_available=recommended.oxygen_units_available,
            )

        from uuid import UUID

        alternatives = [
            RankedCandidate(
                facility_id=UUID(str(alt["facility_id"])),
                facility_code=alt["facility_code"],
                name=alt["name"],
                locality=alt["locality"],
                facility_tier=alt["facility_tier"],
                operational_status=alt["operational_status"],
                distance_km=alt["distance_km"],
                score=alt["score"],
                icu_beds_available=alt["icu_beds_available"],
                general_beds_available=alt["general_beds_available"],
                oxygen_units_available=alt["oxygen_units_available"],
            )
            for alt in (final_state.get("alternatives") or [])
        ]

        trace_steps = [
            MatchTraceStep(
                step_name=step["step_name"],
                tool_name=step["tool_name"],
                step_input=step["step_input"],
                step_output=step["step_output"],
                reasoning_mode=step["reasoning_mode"],
                duration_ms=step["duration_ms"],
            )
            for step in (final_state.get("trace_steps") or [])
        ]

        reasoning_mode = final_state.get("reasoning_mode", "deterministic_fallback")
        matching_note = (
            "LangGraph + Google Gemini tool-assisted reasoning with deterministic eligibility validation."
            if reasoning_mode == "gemini_langgraph"
            else "Deterministic fallback execution (explicitly labeled; not AI-generated reasoning)."
        )

        decision = MatchDecision(
            recommended=recommended,
            alternatives=alternatives,
            reasoning_mode=reasoning_mode,
            fallback_reason=final_state.get("fallback_reason"),
            matching_note=matching_note,
            explanation=final_state.get("explanation", ""),
            status=final_state.get("status", "unfulfilled"),
            trace_steps=trace_steps,
        )

        resolved_meta = {
            "origin_locality": final_state.get("origin_locality"),
            "origin_lat": final_state.get("origin_lat"),
            "origin_lng": final_state.get("origin_lng"),
            "req_icu_beds": final_state.get("req_icu_beds", 0),
            "req_general_beds": final_state.get("req_general_beds", 0),
            "req_oxygen_units": final_state.get("req_oxygen_units", 0),
            "max_radius_km": final_state.get("max_radius_km", 25.0),
            "validation_errors": final_state.get("validation_errors", []),
            "ambiguities": final_state.get("ambiguities", []),
            "prompt_injection_detected": final_state.get("prompt_injection_detected", False),
        }
        return decision, resolved_meta

    def _compile_graph(self, toolkit: Any) -> Any:
        """Build the 10-node bounded LangGraph StateGraph."""

        def interpret_request(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            trigger_type = state.get("trigger_type", "initial_request")

            # On autonomous reassessment, requirements are already validated & persisted; skip redundant parse LLM call
            has_all_explicit = (
                (state.get("explicit_req_icu") is not None or state.get("explicit_req_general") is not None or state.get("explicit_req_oxygen") is not None)
                and (
                    state.get("explicit_origin_locality") is not None
                    or (state.get("explicit_origin_lat") is not None and state.get("explicit_origin_lng") is not None)
                )
            )

            if trigger_type == "autonomous_reassessment" and has_all_explicit:
                traces = _append_trace(
                    state,
                    step_name="interpret_request",
                    tool_name=None,
                    step_input={"trigger_type": trigger_type, "mode": "reuse_validated_requirements"},
                    step_output={"skipped_redundant_llm_parse": True},
                    reasoning_mode="gemini_langgraph" if self.gemini_client.is_configured() else "deterministic_fallback",
                    start_ts=t0,
                )
                return {"step_count": step_count, "trace_steps": traces}

            gemini_used = False
            fallback_reason = state.get("fallback_reason")
            tool_events: list[dict[str, Any]] = []

            if self.gemini_client.is_configured():
                try:
                    extracted, tool_events = self.gemini_client.extract_requirements(
                        state["raw_query"],
                        resolve_locality_tool=toolkit.resolve_supported_locality,
                    )
                    gemini_used = True
                except GeminiUnavailableError as exc:
                    fallback_reason = f"{exc.reason_code}: {exc.detail}"
                    extracted = parse_natural_language_deterministic(state["raw_query"])
            else:
                fallback_reason = "missing_api_key: GEMINI_API_KEY is not configured."
                extracted = parse_natural_language_deterministic(state["raw_query"])

            # Merge explicit caller overrides (explicit structured fields win)
            merged_locality = state.get("explicit_origin_locality") or extracted.origin_locality
            merged_lat = state.get("explicit_origin_lat") if state.get("explicit_origin_lat") is not None else extracted.origin_lat
            merged_lng = state.get("explicit_origin_lng") if state.get("explicit_origin_lng") is not None else extracted.origin_lng
            merged_icu = state.get("explicit_req_icu") if state.get("explicit_req_icu") is not None else (extracted.req_icu_beds or 0)
            merged_gen = state.get("explicit_req_general") if state.get("explicit_req_general") is not None else (extracted.req_general_beds or 0)
            merged_oxy = state.get("explicit_req_oxygen") if state.get("explicit_req_oxygen") is not None else (extracted.req_oxygen_units or 0)
            merged_rad = state.get("explicit_max_radius_km") if state.get("explicit_max_radius_km") is not None else (extracted.max_radius_km or 25.0)

            step_mode = "gemini_langgraph" if gemini_used else "deterministic_fallback"
            traces = _append_trace(
                state,
                step_name="interpret_request",
                tool_name=(
                    toolkit.resolve_supported_locality.name if tool_events else "nlp_requirement_extractor"
                ),
                step_input={"raw_query_length": len(state["raw_query"]), "trigger_type": trigger_type},
                step_output={
                    "gemini_used": gemini_used,
                    "extracted_locality": merged_locality,
                    "req_icu_beds": merged_icu,
                    "req_general_beds": merged_gen,
                    "req_oxygen_units": merged_oxy,
                    "max_radius_km": merged_rad,
                    "prompt_injection_detected": extracted.prompt_injection_detected or state.get("prompt_injection_detected", False),
                    "tool_calls": tool_events,
                },
                reasoning_mode=step_mode,
                start_ts=t0,
            )

            return {
                "origin_locality": merged_locality or "",
                "origin_lat": merged_lat if merged_lat is not None else 0.0,
                "origin_lng": merged_lng if merged_lng is not None else 0.0,
                "req_icu_beds": int(merged_icu),
                "req_general_beds": int(merged_gen),
                "req_oxygen_units": int(merged_oxy),
                "max_radius_km": float(merged_rad),
                "ambiguities": list(extracted.ambiguities),
                "prompt_injection_detected": bool(
                    extracted.prompt_injection_detected
                    or state.get("prompt_injection_detected", False)
                ),
                "gemini_used_for_parse": gemini_used,
                "fallback_reason": fallback_reason,
                "step_count": step_count,
                "trace_steps": traces,
            }

        def validate_requirements(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            errors: list[str] = []

            req_icu = state.get("explicit_req_icu") if state.get("explicit_req_icu") is not None else state.get("req_icu_beds", 0)
            req_gen = state.get("explicit_req_general") if state.get("explicit_req_general") is not None else state.get("req_general_beds", 0)
            req_oxy = state.get("explicit_req_oxygen") if state.get("explicit_req_oxygen") is not None else state.get("req_oxygen_units", 0)
            max_rad = state.get("explicit_max_radius_km") if state.get("explicit_max_radius_km") is not None else state.get("max_radius_km", 25.0)
            locality = (state.get("explicit_origin_locality") or state.get("origin_locality") or "").strip()
            lat = state.get("explicit_origin_lat") if state.get("explicit_origin_lat") is not None else state.get("origin_lat", 0.0)
            lng = state.get("explicit_origin_lng") if state.get("explicit_origin_lng") is not None else state.get("origin_lng", 0.0)

            if (req_icu + req_gen + req_oxy) <= 0:
                errors.append(
                    "Missing or ambiguous resource requirements: specify at least one quantity of ICU beds, general beds, or oxygen units."
                )
            has_coords = (lat != 0.0 and lng != 0.0)
            if not locality and not has_coords:
                errors.append(
                    "Missing origin locality or coordinates: specify a Chhatrapati Sambhajinagar locality (e.g., CIDCO, Jalna Road, Waluj MIDC)."
                )
            elif locality and not has_coords and not is_known_locality(locality):
                errors.append(
                    f"Unsupported or unrecognized locality '{locality}'. Choose a Chhatrapati Sambhajinagar locality or supply coordinates."
                )

            if max_rad <= 0.5 or max_rad > 100.0:
                errors.append("max_radius_km must be between 0.5 and 100.0 km.")

            mode = "gemini_langgraph" if state.get("gemini_used_for_parse") else "deterministic_fallback"
            traces = _append_trace(
                state,
                step_name="validate_requirements",
                tool_name=None,
                step_input={"locality": locality, "req_icu": req_icu, "req_gen": req_gen, "req_oxy": req_oxy, "max_radius_km": max_rad},
                step_output={"valid": len(errors) == 0, "errors": errors},
                reasoning_mode=mode,
                start_ts=t0,
            )
            return {
                "origin_locality": locality or "Custom Coordinates",
                "origin_lat": float(lat),
                "origin_lng": float(lng),
                "req_icu_beds": int(req_icu),
                "req_general_beds": int(req_gen),
                "req_oxygen_units": int(req_oxy),
                "max_radius_km": float(max_rad),
                "validation_errors": errors,
                "status": "invalid" if errors else "",
                "step_count": step_count,
                "trace_steps": traces,
            }

        def discover_facilities(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            facilities = toolkit.query_fictional_facilities.invoke({})
            availability = toolkit.get_synthetic_resource_availability.invoke({})

            traces = _append_trace(
                state,
                step_name="discover_facilities",
                tool_name="query_fictional_facilities+get_synthetic_resource_availability",
                step_input={"snapshot_scope": "Chhatrapati Sambhajinagar"},
                step_output={"facility_count": len(facilities), "synthetic_records": len(availability)},
                reasoning_mode="deterministic_fallback",
                start_ts=t0,
            )
            return {
                "discovered_facilities": facilities,
                "synthetic_availability": availability,
                "step_count": step_count,
                "trace_steps": traces,
            }

        def calculate_distances(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1

            origin_lat = state.get("origin_lat", 0.0)
            origin_lng = state.get("origin_lng", 0.0)
            origin_locality = state.get("origin_locality", "")

            if origin_lat == 0.0 or origin_lng == 0.0:
                loc_info = toolkit.resolve_supported_locality.invoke({"locality_name": origin_locality})
                origin_lat = float(loc_info["latitude"])
                origin_lng = float(loc_info["longitude"])

            distance_map: dict[str, float] = {}
            for fac in state.get("discovered_facilities") or []:
                dist_res = toolkit.calculate_haversine_distance_km.invoke(
                    {
                        "origin_lat": origin_lat,
                        "origin_lng": origin_lng,
                        "target_lat": fac["latitude"],
                        "target_lng": fac["longitude"],
                    }
                )
                distance_map[fac["facility_code"]] = float(dist_res["distance_km"])

            traces = _append_trace(
                state,
                step_name="calculate_distances",
                tool_name=toolkit.calculate_haversine_distance_km.name,
                step_input={"origin_locality": origin_locality, "origin_lat": origin_lat, "origin_lng": origin_lng},
                step_output={"computed_distances": len(distance_map)},
                reasoning_mode="deterministic_fallback",
                start_ts=t0,
            )
            return {
                "origin_lat": origin_lat,
                "origin_lng": origin_lng,
                "distance_map": distance_map,
                "step_count": step_count,
                "trace_steps": traces,
            }

        def evaluate_eligibility(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            result = toolkit.evaluate_facility_eligibility.invoke(
                {
                    "req_icu": state["req_icu_beds"],
                    "req_general": state["req_general_beds"],
                    "req_oxygen": state["req_oxygen_units"],
                    "origin_lat": state["origin_lat"],
                    "origin_lng": state["origin_lng"],
                    "max_radius_km": state["max_radius_km"],
                }
            )
            eligible = result["eligible"]
            excluded = result["excluded_breakdown"]

            traces = _append_trace(
                state,
                step_name="evaluate_eligibility",
                tool_name=toolkit.evaluate_facility_eligibility.name,
                step_input={
                    "req_icu": state["req_icu_beds"],
                    "req_general": state["req_general_beds"],
                    "req_oxygen": state["req_oxygen_units"],
                    "max_radius_km": state["max_radius_km"],
                },
                step_output={"eligible_count": len(eligible), "excluded_breakdown": excluded},
                reasoning_mode="deterministic_fallback",
                start_ts=t0,
            )
            return {
                "eligible_candidates": eligible,
                "excluded_breakdown": excluded,
                "recommended": None if not eligible else state.get("recommended"),
                "alternatives": [] if not eligible else (state.get("alternatives") or []),
                "status": "unfulfilled" if not eligible else state.get("status", ""),
                "step_count": step_count,
                "trace_steps": traces,
            }

        def rank_candidates(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            eligible_codes = [c["facility_code"] for c in (state.get("eligible_candidates") or [])]

            ranked = toolkit.rank_eligible_facilities.invoke(
                {
                    "eligible_facility_codes": eligible_codes,
                    "req_icu": state["req_icu_beds"],
                    "req_general": state["req_general_beds"],
                    "req_oxygen": state["req_oxygen_units"],
                    "origin_lat": state["origin_lat"],
                    "origin_lng": state["origin_lng"],
                    "max_radius_km": state["max_radius_km"],
                }
            )
            recommended = ranked[0] if ranked else None
            alternatives = ranked[1:4] if len(ranked) > 1 else []

            _ = toolkit.get_eligible_alternatives.invoke(
                {"ranked_facility_codes": [c["facility_code"] for c in ranked], "top_n": 3}
            )

            traces = _append_trace(
                state,
                step_name="rank_candidates",
                tool_name="rank_eligible_facilities+get_eligible_alternatives",
                step_input={"eligible_count": len(eligible_codes)},
                step_output={
                    "recommended_code": recommended["facility_code"] if recommended else None,
                    "alternative_codes": [a["facility_code"] for a in alternatives],
                },
                reasoning_mode="deterministic_fallback",
                start_ts=t0,
            )
            status = (
                "reassessed"
                if state.get("trigger_type") == "autonomous_reassessment" and recommended
                else ("active" if recommended else "unfulfilled")
            )
            return {
                "ranked_candidates": ranked,
                "recommended": recommended,
                "alternatives": alternatives,
                "status": status,
                "step_count": step_count,
                "trace_steps": traces,
            }

        def generate_explanation(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            recommended = state.get("recommended")
            alternatives = state.get("alternatives") or []
            excluded = state.get("excluded_breakdown") or {}
            status = state.get("status") or ("active" if recommended else "unfulfilled")

            if state.get("fallback_reason") and state.get("trigger_type") == "initial_request" and not state.get("gemini_used_for_parse"):
                # Parse already fell back due to unavailable Gemini; avoid redundant failing call
                return {
                    "status": status,
                    "step_count": step_count,
                }

            if not self.gemini_client.is_configured():
                return {
                    "status": status,
                    "fallback_reason": state.get("fallback_reason")
                    or "missing_api_key: GEMINI_API_KEY is not configured.",
                    "step_count": step_count,
                }

            try:
                explained = self.gemini_client.generate_grounded_explanation(
                    origin_locality=state["origin_locality"],
                    req_icu=state["req_icu_beds"],
                    req_general=state["req_general_beds"],
                    req_oxygen=state["req_oxygen_units"],
                    max_radius_km=state["max_radius_km"],
                    recommended=recommended,
                    alternatives=alternatives,
                    excluded_breakdown=excluded,
                    trigger_type=state.get("trigger_type", "initial_request"),
                )
                traces = _append_trace(
                    state,
                    step_name="generate_explanation",
                    tool_name="gemini_structured_explanation",
                    step_input={
                        "recommended_code": recommended["facility_code"] if recommended else None,
                        "alternatives_count": len(alternatives),
                    },
                    step_output={"selected_facility_code": explained.selected_facility_code},
                    reasoning_mode="gemini_langgraph",
                    start_ts=t0,
                )
                return {
                    "explanation": explained.summary,
                    "gemini_used_for_explain": True,
                    "reasoning_mode": "gemini_langgraph",
                    "fallback_reason": None,
                    "status": status,
                    "step_count": step_count,
                    "trace_steps": traces,
                }
            except GeminiUnavailableError as exc:
                reason = f"{exc.reason_code}: {exc.detail}"
                traces = _append_trace(
                    state,
                    step_name="generate_explanation",
                    tool_name="gemini_structured_explanation",
                    step_input={"recommended_code": recommended["facility_code"] if recommended else None},
                    step_output={"error": reason},
                    reasoning_mode="deterministic_fallback",
                    start_ts=t0,
                )
                return {
                    "gemini_used_for_explain": False,
                    "fallback_reason": reason,
                    "status": status,
                    "step_count": step_count,
                    "trace_steps": traces,
                }

        def handle_fallback(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            reason = state.get("fallback_reason") or "Gemini reasoning unavailable; deterministic fallback applied."

            if state.get("validation_errors"):
                explanation = "; ".join(state["validation_errors"])
                status = "invalid"
            else:
                explanation = build_deterministic_explanation(
                    recommended=state.get("recommended"),
                    alternatives=state.get("alternatives") or [],
                    origin_locality=state.get("origin_locality", "Unknown"),
                    req_icu=state.get("req_icu_beds", 0),
                    req_general=state.get("req_general_beds", 0),
                    req_oxygen=state.get("req_oxygen_units", 0),
                    max_radius_km=state.get("max_radius_km", 25.0),
                    excluded_breakdown=state.get("excluded_breakdown") or {},
                    trigger_type=state.get("trigger_type", "initial_request"),
                )
                status = state.get("status") or ("active" if state.get("recommended") else "unfulfilled")

            traces = _append_trace(
                state,
                step_name="handle_fallback",
                tool_name=None,
                step_input={"fallback_reason": reason},
                step_output={"status": status, "reasoning_mode": "deterministic_fallback"},
                reasoning_mode="deterministic_fallback",
                start_ts=t0,
            )
            return {
                "explanation": explanation,
                "reasoning_mode": "deterministic_fallback",
                "fallback_reason": reason,
                "status": status,
                "step_count": step_count,
                "trace_steps": traces,
            }

        def validate_result(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            recommended = state.get("recommended")
            ranked = state.get("ranked_candidates") or []
            ranked_codes = {c["facility_code"] for c in ranked}
            explanation = state.get("explanation", "")
            reasoning_mode = state.get("reasoning_mode", "deterministic_fallback")
            fallback_reason = state.get("fallback_reason")

            grounding_ok = True
            if recommended is not None and recommended["facility_code"] not in ranked_codes:
                grounding_ok = False
            lowered_exp = explanation.casefold()
            if any(phrase in lowered_exp for phrase in CLINICAL_CLAIM_PHRASES):
                grounding_ok = False
            if recommended is not None and recommended["facility_code"] not in explanation and recommended["name"] not in explanation:
                grounding_ok = False

            if not grounding_ok or not explanation.strip():
                reasoning_mode = "deterministic_fallback"
                fallback_reason = fallback_reason or "guardrail_validation: Rewrote explanation from validated deterministic facts."
                explanation = build_deterministic_explanation(
                    recommended=recommended,
                    alternatives=state.get("alternatives") or [],
                    origin_locality=state.get("origin_locality", "Unknown"),
                    req_icu=state.get("req_icu_beds", 0),
                    req_general=state.get("req_general_beds", 0),
                    req_oxygen=state.get("req_oxygen_units", 0),
                    max_radius_km=state.get("max_radius_km", 25.0),
                    excluded_breakdown=state.get("excluded_breakdown") or {},
                    trigger_type=state.get("trigger_type", "initial_request"),
                )

            traces = _append_trace(
                state,
                step_name="validate_result",
                tool_name=None,
                step_input={"step_count": step_count, "max_steps": state.get("max_steps", 12)},
                step_output={"grounding_valid": grounding_ok, "final_reasoning_mode": reasoning_mode},
                reasoning_mode=reasoning_mode,
                start_ts=t0,
            )
            return {
                "explanation": explanation,
                "reasoning_mode": reasoning_mode,
                "fallback_reason": fallback_reason,
                "step_count": step_count,
                "trace_steps": traces,
            }

        def record_trace(state: AgentState) -> dict[str, Any]:
            t0 = time.perf_counter()
            step_count = state.get("step_count", 0) + 1
            mode = state.get("reasoning_mode", "deterministic_fallback")
            traces = _append_trace(
                state,
                step_name="record_trace",
                tool_name=None,
                step_input={"total_steps": step_count},
                step_output={
                    "final_status": state.get("status"),
                    "recommended_facility_code": (
                        state["recommended"]["facility_code"]
                        if state.get("recommended")
                        else None
                    ),
                    "alternatives_count": len(state.get("alternatives") or []),
                    "reasoning_mode": mode,
                },
                reasoning_mode=mode,
                start_ts=t0,
            )
            return {"step_count": step_count, "trace_steps": traces}

        # Conditional edge routers
        def route_after_validation(state: AgentState) -> str:
            if state.get("validation_errors") or state.get("step_count", 0) >= state.get("max_steps", 12):
                return "handle_fallback"
            return "discover_facilities"

        def route_after_eligibility(state: AgentState) -> str:
            if not (state.get("eligible_candidates") or []):
                return "generate_explanation"
            return "rank_candidates"

        def route_after_explanation(state: AgentState) -> str:
            if state.get("gemini_used_for_explain"):
                return "validate_result"
            return "handle_fallback"

        workflow = StateGraph(AgentState)
        workflow.add_node("interpret_request", interpret_request)
        workflow.add_node("validate_requirements", validate_requirements)
        workflow.add_node("discover_facilities", discover_facilities)
        workflow.add_node("calculate_distances", calculate_distances)
        workflow.add_node("evaluate_eligibility", evaluate_eligibility)
        workflow.add_node("rank_candidates", rank_candidates)
        workflow.add_node("generate_explanation", generate_explanation)
        workflow.add_node("handle_fallback", handle_fallback)
        workflow.add_node("validate_result", validate_result)
        workflow.add_node("record_trace", record_trace)

        workflow.add_edge(START, "interpret_request")
        workflow.add_edge("interpret_request", "validate_requirements")
        workflow.add_conditional_edges(
            "validate_requirements",
            route_after_validation,
            {
                "handle_fallback": "handle_fallback",
                "discover_facilities": "discover_facilities",
            },
        )
        workflow.add_edge("discover_facilities", "calculate_distances")
        workflow.add_edge("calculate_distances", "evaluate_eligibility")
        workflow.add_conditional_edges(
            "evaluate_eligibility",
            route_after_eligibility,
            {
                "rank_candidates": "rank_candidates",
                "generate_explanation": "generate_explanation",
            },
        )
        workflow.add_edge("rank_candidates", "generate_explanation")
        workflow.add_conditional_edges(
            "generate_explanation",
            route_after_explanation,
            {
                "validate_result": "validate_result",
                "handle_fallback": "handle_fallback",
            },
        )
        workflow.add_edge("handle_fallback", "validate_result")
        workflow.add_edge("validate_result", "record_trace")
        workflow.add_edge("record_trace", END)

        return workflow.compile()
