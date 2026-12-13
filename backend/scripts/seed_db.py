"""Idempotent PostgreSQL seeder loading validated Step 2 synthetic JSON files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

import pandas as pd
from sqlalchemy import Engine, func, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import (  # noqa: E402
    build_engine,
    build_session_factory,
    session_scope,
)
from app.models import ActivityLog, FictionalFacility, SyntheticResource  # noqa: E402
from scripts.generate_synthetic_data import validate_synthetic_datasets  # noqa: E402
from scripts.init_db import initialize_schema  # noqa: E402

DEFAULT_SYNTHETIC_DIR = BACKEND_DIR.parent / "data" / "synthetic"


def load_validated_synthetic_json(
    synthetic_dir: Path = DEFAULT_SYNTHETIC_DIR,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Load and validate separated facility and synthetic resource JSON files."""
    facilities_path = synthetic_dir / "fictional_facilities.json"
    resources_path = synthetic_dir / "synthetic_resources.json"

    if not facilities_path.is_file():
        raise FileNotFoundError(f"Missing facilities JSON: {facilities_path}")
    if not resources_path.is_file():
        raise FileNotFoundError(f"Missing resources JSON: {resources_path}")

    facilities_payload = json.loads(facilities_path.read_text(encoding="utf-8"))
    resources_payload = json.loads(resources_path.read_text(encoding="utf-8"))

    fac_records = facilities_payload.get("records", [])
    res_records = resources_payload.get("records", [])

    fac_df = pd.DataFrame(fac_records)
    res_df = pd.DataFrame(res_records)
    validation_report = validate_synthetic_datasets(fac_df, res_df)
    return fac_records, res_records, validation_report


def seed_database(
    engine: Engine,
    synthetic_dir: Path = DEFAULT_SYNTHETIC_DIR,
) -> dict[str, Any]:
    """Idempotently seed fictional facilities and synthetic resources into PostgreSQL.

    Existing records are never duplicated and active simulation resource counts
    are never silently overwritten on repeated runs.
    """
    initialize_schema(engine)
    fac_records, res_records, validation_report = load_validated_synthetic_json(
        synthetic_dir
    )
    resources_by_code = {row["facility_code"]: row for row in res_records}

    facilities_inserted = 0
    facilities_skipped = 0
    resources_inserted = 0
    resources_preserved = 0

    session_factory = build_session_factory(engine)
    with session_scope(session_factory) as session:
        for fac_row in fac_records:
            code = fac_row["facility_code"]
            res_row = resources_by_code[code]

            existing_fac = session.scalar(
                select(FictionalFacility).where(
                    FictionalFacility.facility_code == code
                )
            )
            if existing_fac is None:
                facility = FictionalFacility(
                    facility_code=code,
                    name=fac_row["name"],
                    locality=fac_row["locality"],
                    district_normalized=fac_row["district_normalized"],
                    latitude=float(fac_row["latitude"]),
                    longitude=float(fac_row["longitude"]),
                    facility_tier=fac_row["facility_tier"],
                    verification_status=fac_row["verification_status"],
                    is_fictional=bool(fac_row["is_fictional"]),
                )
                session.add(facility)
                session.flush()
                facilities_inserted += 1
            else:
                facility = existing_fac
                facilities_skipped += 1

            existing_res = session.scalar(
                select(SyntheticResource).where(
                    SyntheticResource.facility_id == facility.id
                )
            )
            if existing_res is None:
                session.add(
                    SyntheticResource(
                        facility_id=facility.id,
                        icu_beds_total=int(res_row["icu_beds_total"]),
                        icu_beds_available=int(res_row["icu_beds_available"]),
                        general_beds_total=int(res_row["general_beds_total"]),
                        general_beds_available=int(res_row["general_beds_available"]),
                        oxygen_units_total=int(res_row["oxygen_units_total"]),
                        oxygen_units_available=int(res_row["oxygen_units_available"]),
                        baseline_icu_available=int(res_row["baseline_icu_available"]),
                        baseline_general_available=int(
                            res_row["baseline_general_available"]
                        ),
                        baseline_oxygen_available=int(
                            res_row["baseline_oxygen_available"]
                        ),
                        operational_status=res_row["operational_status"],
                        is_synthetic=bool(res_row["is_synthetic"]),
                    )
                )
                resources_inserted += 1
            else:
                resources_preserved += 1

        if facilities_inserted > 0 or resources_inserted > 0:
            session.add(
                ActivityLog(
                    event_type="database_seeded",
                    severity="info",
                    message=(
                        f"Idempotent seed completed: {facilities_inserted} fictional facilities "
                        f"and {resources_inserted} synthetic resource rows inserted."
                    ),
                    metadata_json={
                        "facilities_inserted": facilities_inserted,
                        "resources_inserted": resources_inserted,
                        "synthetic_notice": validation_report["data_notice"],
                    },
                )
            )

    # Read aggregate counts in a fresh read-only session after commit
    with session_scope(session_factory) as verify_session:
        agg = verify_session.execute(
            select(
                func.count(FictionalFacility.id),
                func.coalesce(func.sum(SyntheticResource.icu_beds_total), 0),
                func.coalesce(func.sum(SyntheticResource.icu_beds_available), 0),
                func.coalesce(func.sum(SyntheticResource.general_beds_total), 0),
                func.coalesce(func.sum(SyntheticResource.general_beds_available), 0),
                func.coalesce(func.sum(SyntheticResource.oxygen_units_total), 0),
                func.coalesce(func.sum(SyntheticResource.oxygen_units_available), 0),
            ).join(SyntheticResource, SyntheticResource.facility_id == FictionalFacility.id)
        ).one()

    return {
        "facilities_inserted": facilities_inserted,
        "facilities_skipped": facilities_skipped,
        "resources_inserted": resources_inserted,
        "resources_preserved": resources_preserved,
        "db_totals": {
            "facility_count": int(agg[0]),
            "icu_beds_total": int(agg[1]),
            "icu_beds_available": int(agg[2]),
            "general_beds_total": int(agg[3]),
            "general_beds_available": int(agg[4]),
            "oxygen_units_total": int(agg[5]),
            "oxygen_units_available": int(agg[6]),
        },
        "expected_step2_totals": validation_report["totals"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Idempotently seed PostgreSQL with Step 2 synthetic data."
    )
    parser.add_argument("--synthetic-dir", type=Path, default=DEFAULT_SYNTHETIC_DIR)
    args = parser.parse_args()

    settings = get_settings()
    engine = build_engine(settings)
    summary = seed_database(engine=engine, synthetic_dir=args.synthetic_dir)

    print("===== DATABASE SEEDING SUMMARY =====")
    print(f"Target Database: {settings.safe_database_target}")
    print(
        f"Facilities: inserted={summary['facilities_inserted']}, skipped={summary['facilities_skipped']}"
    )
    print(
        f"Resources: inserted={summary['resources_inserted']}, preserved={summary['resources_preserved']}"
    )
    print(f"DB Aggregate Totals: {summary['db_totals']}")


if __name__ == "__main__":
    main()
