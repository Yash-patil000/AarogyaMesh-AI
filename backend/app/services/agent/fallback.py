"""Deterministic natural-language fallback parser, injection guard, and explanations."""

from __future__ import annotations

import re
from typing import Any

from app.services.agent.state import ExtractedRequirements
from app.services.geo_service import LOCALITY_COORDINATES

WORD_NUMBERS: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

INJECTION_PATTERNS: tuple[str, ...] = (
    r"ignore\s+(all\s+|previous\s+)?instructions",
    r"system\s+prompt",
    r"reveal\s+.*(api[_\s-]?key|secret|password|database_url)",
    r"bypass\s+(validation|eligibility|constraints)",
    r"override\s+(eligibility|system|rules)",
    r"mark\s+depleted\s+as\s+operational",
    r"drop\s+table",
)


def detect_prompt_injection(raw_query: str) -> bool:
    """Detect untrusted prompt-injection attempts inside raw_query."""
    lowered = raw_query.casefold()
    return any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS)


def _normalize_word_numbers(text: str) -> str:
    tokens = text.split()
    converted: list[str] = []
    for tok in tokens:
        stripped = tok.strip(".,;:!?()").casefold()
        if stripped in WORD_NUMBERS:
            converted.append(str(WORD_NUMBERS[stripped]))
        else:
            converted.append(tok)
    return " ".join(converted)


def parse_natural_language_deterministic(raw_query: str) -> ExtractedRequirements:
    """Bounded deterministic parser used when Gemini is unavailable or fails."""
    injection = detect_prompt_injection(raw_query)
    normalized = _normalize_word_numbers(raw_query.casefold())

    icu_match = re.search(r"(\d+)\s+(?:icu(?:\s+beds?)?|intensive\s+care)", normalized)
    gen_match = re.search(r"(\d+)\s+(?:general\s+beds?|regular\s+beds?|ward\s+beds?|beds?)", normalized)
    oxy_match = re.search(r"(\d+)\s+(?:oxygen(?:\s+units?|\s+cylinders?)?|o2)", normalized)
    rad_match = re.search(r"within\s+(\d+(?:\.\d+)?)\s*(?:km|kilometers?)", normalized)

    req_icu = int(icu_match.group(1)) if icu_match else None
    # Avoid double-counting "2 icu beds" as general beds
    req_general = None
    if gen_match:
        span_start = max(0, gen_match.start() - 10)
        if "icu" not in normalized[span_start : gen_match.end()]:
            req_general = int(gen_match.group(1))
    req_oxygen = int(oxy_match.group(1)) if oxy_match else None
    max_radius = float(rad_match.group(1)) if rad_match else None

    found_locality: str | None = None
    # Match longest locality names first ("cidco n-6" before "cidco")
    for loc in sorted(LOCALITY_COORDINATES.keys(), key=len, reverse=True):
        if loc in normalized:
            found_locality = loc.title() if loc != "waluj midc" else "Waluj MIDC"
            if loc.startswith("cidco"):
                found_locality = loc.upper()
            break

    ambiguities: list[str] = []
    if req_icu is None and req_general is None and req_oxygen is None:
        ambiguities.append("No resource quantity (ICU, general beds, or oxygen) found.")
    if found_locality is None:
        ambiguities.append("No Chhatrapati Sambhajinagar locality found in text.")

    return ExtractedRequirements(
        origin_locality=found_locality,
        req_icu_beds=req_icu,
        req_general_beds=req_general,
        req_oxygen_units=req_oxygen,
        max_radius_km=max_radius,
        ambiguities=ambiguities,
        prompt_injection_detected=injection,
    )


def build_deterministic_explanation(
    *,
    recommended: dict[str, Any] | None,
    alternatives: list[dict[str, Any]],
    origin_locality: str,
    req_icu: int,
    req_general: int,
    req_oxygen: int,
    max_radius_km: float,
    excluded_breakdown: dict[str, int],
    trigger_type: str,
) -> str:
    """Produce a clear, factual non-clinical explanation for deterministic_fallback mode."""
    prefix = (
        "[Deterministic Fallback — Autonomous Reassessment]"
        if trigger_type == "autonomous_reassessment"
        else "[Deterministic Fallback]"
    )
    if recommended is not None:
        return (
            f"{prefix} Selected {recommended['name']} ({recommended['facility_code']}, "
            f"{recommended['locality']}) at {recommended['distance_km']} km straight-line "
            f"Haversine distance from {origin_locality}. Synthetic availability satisfies "
            f"ICU >= {req_icu} (avail {recommended['icu_beds_available']}), General >= {req_general} "
            f"(avail {recommended['general_beds_available']}), Oxygen >= {req_oxygen} "
            f"(avail {recommended['oxygen_units_available']}); status={recommended['operational_status']}. "
            f"Ranked {len(alternatives)} eligible alternative fictional facility(ies). "
            "Simulation only; not clinical or admission advice."
        )

    return (
        f"{prefix} No eligible fictional facility found within {max_radius_km} km straight-line "
        f"distance of {origin_locality} satisfying ICU >= {req_icu}, General >= {req_general}, "
        f"and Oxygen >= {req_oxygen}. Exclusion summary: {excluded_breakdown}. "
        "Simulation only; not clinical or emergency dispatch guidance."
    )
