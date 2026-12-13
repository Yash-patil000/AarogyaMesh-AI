"""Reproducible synthetic dataset generator and validator for AarogyaMesh AI.

Generates separated directory metadata (fictional healthcare facilities in
Chhatrapati Sambhajinagar) and synthetic resource telemetry (ICU beds, general
beds, oxygen units, and operational status) using a fixed random seed.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

DEFAULT_SEED = 20261213
TARGET_DISTRICT = "Chhatrapati Sambhajinagar"
VERIFICATION_STATUS = "fictional_demo"
DATA_NOTICE = (
    "SIMULATION ONLY — Fictional facilities and synthetic resource availability "
    "for Chhatrapati Sambhajinagar. Not real hospital records or clinical guidance."
)

# Chhatrapati Sambhajinagar district bounding box for prototype coordinate validation
LAT_MIN, LAT_MAX = 19.75, 19.98
LNG_MIN, LNG_MAX = 75.15, 75.48
MIN_FACILITY_COUNT = 12
MAX_FACILITY_COUNT = 15
MIN_PAIRWISE_DISTANCE_KM = 0.25

FACILITY_REQUIRED_COLUMNS = {
    "facility_code",
    "name",
    "locality",
    "district_normalized",
    "latitude",
    "longitude",
    "facility_tier",
    "verification_status",
    "is_fictional",
}

RESOURCE_REQUIRED_COLUMNS = {
    "facility_code",
    "icu_beds_total",
    "icu_beds_available",
    "general_beds_total",
    "general_beds_available",
    "oxygen_units_total",
    "oxygen_units_available",
    "baseline_icu_available",
    "baseline_general_available",
    "baseline_oxygen_available",
    "operational_status",
    "is_synthetic",
    "generated_at",
}

ALLOWED_STATUSES = {"operational", "strained", "depleted"}

TIER_CAPACITY_RANGES: dict[str, dict[str, tuple[int, int]]] = {
    "Tertiary Hub": {"icu": (12, 20), "general": (60, 100), "oxygen": (36, 60)},
    "Secondary Center": {"icu": (6, 12), "general": (30, 60), "oxygen": (18, 36)},
    "Primary & ICU Support": {"icu": (4, 8), "general": (20, 36), "oxygen": (12, 24)},
    "Trauma & Support Unit": {"icu": (6, 10), "general": (26, 46), "oxygen": (16, 30)},
    "Community Clinic": {"icu": (2, 4), "general": (12, 24), "oxygen": (8, 16)},
}


@dataclass(frozen=True)
class FictionalFacilitySpec:
    """Static definition of a fictional Chhatrapati Sambhajinagar facility."""

    facility_code: str
    name: str
    locality: str
    latitude: float
    longitude: float
    facility_tier: str


FICTIONAL_FACILITY_SPECS: tuple[FictionalFacilitySpec, ...] = (
    FictionalFacilitySpec(
        "CSN-SIM-001",
        "Sahyadri Horizon Care Hub (Fictional)",
        "CIDCO N-1",
        19.8758,
        75.3562,
        "Tertiary Hub",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-002",
        "Deccan Sentinel Medical Center (Fictional)",
        "Jalna Road",
        19.8762,
        75.3433,
        "Tertiary Hub",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-003",
        "Ellora Ridge Community Hospital (Fictional)",
        "Garkheda",
        19.8602,
        75.3418,
        "Secondary Center",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-004",
        "Paithan Gate Relief Institute (Fictional)",
        "Paithan Road",
        19.8555,
        75.3185,
        "Secondary Center",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-005",
        "Waluj Industrial MedMesh Clinic (Fictional)",
        "Waluj MIDC",
        19.8180,
        75.2360,
        "Trauma & Support Unit",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-006",
        "Chikalthana Pulse Care Center (Fictional)",
        "Chikalthana",
        19.8675,
        75.3945,
        "Secondary Center",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-007",
        "Kranti Chowk Civic Health Node (Fictional)",
        "Kranti Chowk",
        19.8740,
        75.3245,
        "Primary & ICU Support",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-008",
        "Cantonment Ridge Care Unit (Fictional)",
        "Cantonment",
        19.8825,
        75.2980,
        "Secondary Center",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-009",
        "Harsul Valley Medical Node (Fictional)",
        "Harsul",
        19.9140,
        75.3320,
        "Community Clinic",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-010",
        "Satara Parisar Lifeline Center (Fictional)",
        "Satara Parisar",
        19.8390,
        75.3370,
        "Secondary Center",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-011",
        "Osmanpura Apex Care (Fictional)",
        "Osmanpura",
        19.8688,
        75.3230,
        "Primary & ICU Support",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-012",
        "Mukundwadi Oxygen & Bed Hub (Fictional)",
        "Mukundwadi",
        19.8655,
        75.3775,
        "Secondary Center",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-013",
        "Padampura Care Sanctuary (Fictional)",
        "Padampura",
        19.8670,
        75.3125,
        "Community Clinic",
    ),
    FictionalFacilitySpec(
        "CSN-SIM-014",
        "Seven Hills Corridor Clinic (Fictional)",
        "CIDCO N-6",
        19.8712,
        75.3670,
        "Tertiary Hub",
    ),
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 points."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return 2.0 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _derive_operational_status(
    icu_avail: int,
    icu_total: int,
    general_avail: int,
    general_total: int,
    oxygen_avail: int,
    oxygen_total: int,
) -> str:
    """Derive synthetic operational status from remaining capacity ratios."""
    if icu_avail == 0 and general_avail == 0 and oxygen_avail == 0:
        return "depleted"

    icu_ratio = icu_avail / icu_total if icu_total > 0 else 0.0
    gen_ratio = general_avail / general_total if general_total > 0 else 0.0
    oxy_ratio = oxygen_avail / oxygen_total if oxygen_total > 0 else 0.0
    min_ratio = min(icu_ratio, gen_ratio, oxy_ratio)

    if icu_avail == 0 or oxygen_avail <= 2 or min_ratio < 0.25:
        return "strained"
    return "operational"


def generate_synthetic_dataframes(
    seed: int = DEFAULT_SEED,
    generated_at: str | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate separated fictional facility and synthetic resource DataFrames."""
    rng = np.random.default_rng(seed)
    timestamp = generated_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    facility_rows: list[dict[str, Any]] = []
    resource_rows: list[dict[str, Any]] = []

    # Assign 1 depleted and 2 strained indices deterministically via seeded permutation
    profile_indices = rng.permutation(len(FICTIONAL_FACILITY_SPECS))
    depleted_idx = int(profile_indices[0])
    strained_indices = {int(profile_indices[1]), int(profile_indices[2])}

    for idx, spec in enumerate(FICTIONAL_FACILITY_SPECS):
        ranges = TIER_CAPACITY_RANGES[spec.facility_tier]
        icu_total = int(rng.integers(ranges["icu"][0], ranges["icu"][1] + 1))
        gen_total = int(rng.integers(ranges["general"][0], ranges["general"][1] + 1))
        oxy_total = int(rng.integers(ranges["oxygen"][0], ranges["oxygen"][1] + 1))

        if idx == depleted_idx:
            icu_avail, gen_avail, oxy_avail = 0, 0, 0
        elif idx in strained_indices:
            icu_avail = int(rng.integers(0, max(2, icu_total // 4) + 1))
            gen_avail = int(rng.integers(2, max(4, gen_total // 4) + 1))
            oxy_avail = int(rng.integers(1, max(3, oxy_total // 5) + 1))
        else:
            icu_avail = int(rng.integers(max(2, icu_total // 3), icu_total + 1))
            gen_avail = int(rng.integers(max(6, gen_total // 3), gen_total + 1))
            oxy_avail = int(rng.integers(max(4, oxy_total // 3), oxy_total + 1))

        status = _derive_operational_status(
            icu_avail, icu_total, gen_avail, gen_total, oxy_avail, oxy_total
        )

        facility_rows.append(
            {
                "facility_code": spec.facility_code,
                "name": spec.name,
                "locality": spec.locality,
                "district_normalized": TARGET_DISTRICT,
                "latitude": round(spec.latitude, 6),
                "longitude": round(spec.longitude, 6),
                "facility_tier": spec.facility_tier,
                "verification_status": VERIFICATION_STATUS,
                "is_fictional": True,
            }
        )

        resource_rows.append(
            {
                "facility_code": spec.facility_code,
                "icu_beds_total": icu_total,
                "icu_beds_available": icu_avail,
                "general_beds_total": gen_total,
                "general_beds_available": gen_avail,
                "oxygen_units_total": oxy_total,
                "oxygen_units_available": oxy_avail,
                "baseline_icu_available": icu_avail,
                "baseline_general_available": gen_avail,
                "baseline_oxygen_available": oxy_avail,
                "operational_status": status,
                "is_synthetic": True,
                "generated_at": timestamp,
            }
        )

    return pd.DataFrame(facility_rows), pd.DataFrame(resource_rows)


def validate_synthetic_datasets(
    facilities_df: pd.DataFrame,
    resources_df: pd.DataFrame,
) -> dict[str, Any]:
    """Validate schema, coordinates, capacity bounds, duplicates, and governance."""
    missing_fac_cols = FACILITY_REQUIRED_COLUMNS - set(facilities_df.columns)
    if missing_fac_cols:
        raise ValueError(f"Missing facility columns: {sorted(missing_fac_cols)}")

    missing_res_cols = RESOURCE_REQUIRED_COLUMNS - set(resources_df.columns)
    if missing_res_cols:
        raise ValueError(f"Missing resource columns: {sorted(missing_res_cols)}")

    count = len(facilities_df)
    if not (MIN_FACILITY_COUNT <= count <= MAX_FACILITY_COUNT):
        raise ValueError(
            f"Facility count {count} outside required [{MIN_FACILITY_COUNT}, {MAX_FACILITY_COUNT}] range"
        )

    if len(resources_df) != count:
        raise ValueError("Facility and resource record counts must match 1:1")

    if facilities_df.isna().any().any() or resources_df.isna().any().any():
        raise ValueError("Null values detected in generated synthetic datasets")

    # Duplicate checks
    if facilities_df["facility_code"].duplicated().any():
        raise ValueError("Duplicate facility_code detected")
    if facilities_df.duplicated(subset=["name", "locality"]).any():
        raise ValueError("Duplicate (name, locality) pair detected")
    if facilities_df.duplicated(subset=["latitude", "longitude"]).any():
        raise ValueError("Duplicate geographic coordinates detected")
    if set(facilities_df["facility_code"]) != set(resources_df["facility_code"]):
        raise ValueError("Mismatch between facility_code keys in facilities and resources")

    # Coordinate bounds & pairwise spatial separation
    lats = pd.to_numeric(facilities_df["latitude"], errors="raise")
    lngs = pd.to_numeric(facilities_df["longitude"], errors="raise")
    if not (lats.between(LAT_MIN, LAT_MAX).all() and lngs.between(LNG_MIN, LNG_MAX).all()):
        raise ValueError("One or more coordinates fall outside Chhatrapati Sambhajinagar bounds")

    coords = list(zip(lats.tolist(), lngs.tolist()))
    min_pair_km = float("inf")
    for i in range(len(coords)):
        for j in range(i + 1, len(coords)):
            dist = haversine_km(coords[i][0], coords[i][1], coords[j][0], coords[j][1])
            min_pair_km = min(min_pair_km, dist)
            if dist < MIN_PAIRWISE_DISTANCE_KM:
                raise ValueError(
                    f"Facilities too close ({dist:.3f} km < {MIN_PAIRWISE_DISTANCE_KM} km)"
                )

    # Governance checks
    if not bool((facilities_df["is_fictional"] == True).all()):  # noqa: E712
        raise ValueError("All facilities must have is_fictional=True")
    if not bool((facilities_df["verification_status"] == VERIFICATION_STATUS).all()):
        raise ValueError("All facilities must carry fictional_demo verification_status")
    if not bool((facilities_df["district_normalized"] == TARGET_DISTRICT).all()):
        raise ValueError("All facilities must match normalized district")
    if not bool((resources_df["is_synthetic"] == True).all()):  # noqa: E712
        raise ValueError("All resource rows must have is_synthetic=True")

    # Capacity & status checks
    for prefix in ("icu_beds", "general_beds", "oxygen_units"):
        total = resources_df[f"{prefix}_total"]
        avail = resources_df[f"{prefix}_available"]
        if (total < 0).any() or (avail < 0).any() or (avail > total).any():
            raise ValueError(f"Capacity bounds violated for {prefix}")

    for base_col, avail_col in (
        ("baseline_icu_available", "icu_beds_available"),
        ("baseline_general_available", "general_beds_available"),
        ("baseline_oxygen_available", "oxygen_units_available"),
    ):
        if not (resources_df[base_col] == resources_df[avail_col]).all():
            raise ValueError(f"Baseline mismatch between {base_col} and {avail_col}")

    if not set(resources_df["operational_status"]).issubset(ALLOWED_STATUSES):
        raise ValueError("Unexpected operational_status value")

    depleted_rows = resources_df[resources_df["operational_status"] == "depleted"]
    if not depleted_rows.empty:
        nonzero_depleted = (
            (depleted_rows["icu_beds_available"] > 0)
            | (depleted_rows["general_beds_available"] > 0)
            | (depleted_rows["oxygen_units_available"] > 0)
        )
        if nonzero_depleted.any():
            raise ValueError("Depleted facilities must have 0 available resources")

    status_counts = resources_df["operational_status"].value_counts().to_dict()
    return {
        "project": "AarogyaMesh AI",
        "target_district": TARGET_DISTRICT,
        "data_notice": DATA_NOTICE,
        "facility_count": count,
        "resource_record_count": len(resources_df),
        "distinct_localities": int(facilities_df["locality"].nunique()),
        "duplicate_facility_codes": 0,
        "duplicate_coordinates": 0,
        "min_pairwise_distance_km": round(min_pair_km, 3),
        "totals": {
            "icu_beds_total": int(resources_df["icu_beds_total"].sum()),
            "icu_beds_available": int(resources_df["icu_beds_available"].sum()),
            "general_beds_total": int(resources_df["general_beds_total"].sum()),
            "general_beds_available": int(resources_df["general_beds_available"].sum()),
            "oxygen_units_total": int(resources_df["oxygen_units_total"].sum()),
            "oxygen_units_available": int(resources_df["oxygen_units_available"].sum()),
        },
        "operational_status_breakdown": {
            status: int(status_counts.get(status, 0)) for status in sorted(ALLOWED_STATUSES)
        },
        "validation_passed": True,
    }


def write_synthetic_outputs(
    output_dir: Path,
    seed: int = DEFAULT_SEED,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Generate, validate, and write separated JSON artifacts to output_dir."""
    facilities_df, resources_df = generate_synthetic_dataframes(
        seed=seed, generated_at=generated_at
    )
    report = validate_synthetic_datasets(facilities_df, resources_df)
    report["random_seed"] = seed

    output_dir.mkdir(parents=True, exist_ok=True)

    facilities_payload = {
        "notice": DATA_NOTICE,
        "district": TARGET_DISTRICT,
        "random_seed": seed,
        "records": facilities_df.to_dict(orient="records"),
    }
    resources_payload = {
        "notice": DATA_NOTICE,
        "is_synthetic": True,
        "random_seed": seed,
        "records": resources_df.to_dict(orient="records"),
    }

    (output_dir / "fictional_facilities.json").write_text(
        json.dumps(facilities_payload, indent=2), encoding="utf-8"
    )
    (output_dir / "synthetic_resources.json").write_text(
        json.dumps(resources_payload, indent=2), encoding="utf-8"
    )
    (output_dir / "synthetic_validation_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate and validate synthetic Chhatrapati Sambhajinagar datasets."
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "synthetic",
    )
    args = parser.parse_args()

    report = write_synthetic_outputs(output_dir=args.output_dir, seed=args.seed)
    print("===== SYNTHETIC DATA GENERATION =====")
    print(f"District: {report['target_district']}")
    print(f"Seed: {report['random_seed']}")
    print(f"Fictional Facilities: {report['facility_count']}")
    print(f"Distinct Localities: {report['distinct_localities']}")
    print(
        f"Available / Total ICU Beds: {report['totals']['icu_beds_available']} / {report['totals']['icu_beds_total']}"
    )
    print(
        f"Available / Total General Beds: {report['totals']['general_beds_available']} / {report['totals']['general_beds_total']}"
    )
    print(
        f"Available / Total Oxygen Units: {report['totals']['oxygen_units_available']} / {report['totals']['oxygen_units_total']}"
    )
    print(f"Status Breakdown: {report['operational_status_breakdown']}")
    print(f"Output Directory: {args.output_dir}")
    print("Validation Passed: True")


if __name__ == "__main__":
    main()
