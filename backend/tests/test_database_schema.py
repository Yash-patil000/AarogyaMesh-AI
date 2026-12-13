"""Automated PostgreSQL integration tests for Step 3 schema, seeding, and constraints."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import (  # noqa: E402
    build_engine,
    build_session_factory,
    check_database_connectivity,
    session_scope,
)
from app.models import (  # noqa: E402
    ActivityLog,
    FictionalFacility,
    SchemaVersion,
    SyntheticResource,
)
from scripts.init_db import initialize_schema  # noqa: E402
from scripts.seed_db import seed_database  # noqa: E402

SYNTHETIC_REPORT_PATH = (
    BACKEND_DIR.parent / "data" / "synthetic" / "synthetic_validation_report.json"
)


@pytest.fixture(scope="module")
def db_engine():
    settings = get_settings()
    engine = build_engine(settings)
    yield engine
    engine.dispose()


def test_postgresql_connectivity(db_engine) -> None:
    info = check_database_connectivity(db_engine)
    assert info["status"] == "connected"
    assert "PostgreSQL 16" in info["server_version"]


def test_schema_initialization_creates_expected_tables(db_engine) -> None:
    result = initialize_schema(db_engine)
    expected_tables = {
        "schema_versions",
        "fictional_facilities",
        "synthetic_resources",
        "resource_requests",
        "reassessment_history",
        "agent_execution_logs",
        "activity_logs",
    }
    assert expected_tables.issubset(set(result["tables"]))
    assert result["schema_version"] == "v1.1.0"


def test_idempotent_seeding_and_aggregate_totals(db_engine) -> None:
    expected_report = json.loads(SYNTHETIC_REPORT_PATH.read_text(encoding="utf-8"))

    first_summary = seed_database(db_engine)
    second_summary = seed_database(db_engine)

    assert second_summary["facilities_inserted"] == 0
    assert second_summary["resources_inserted"] == 0
    assert second_summary["facilities_skipped"] == 14
    assert second_summary["resources_preserved"] == 14

    assert first_summary["db_totals"]["facility_count"] == 14
    assert second_summary["db_totals"]["facility_count"] == 14
    assert second_summary["db_totals"]["icu_beds_total"] == expected_report["totals"]["icu_beds_total"]
    assert second_summary["db_totals"]["icu_beds_available"] == expected_report["totals"]["icu_beds_available"]
    assert second_summary["db_totals"]["general_beds_total"] == expected_report["totals"]["general_beds_total"]
    assert second_summary["db_totals"]["general_beds_available"] == expected_report["totals"]["general_beds_available"]
    assert second_summary["db_totals"]["oxygen_units_total"] == expected_report["totals"]["oxygen_units_total"]
    assert second_summary["db_totals"]["oxygen_units_available"] == expected_report["totals"]["oxygen_units_available"]


def test_re_seeding_preserves_active_simulation_state(db_engine) -> None:
    session_factory = build_session_factory(db_engine)
    with session_scope(session_factory) as session:
        res = session.scalar(
            select(SyntheticResource)
            .join(FictionalFacility)
            .where(FictionalFacility.facility_code == "CSN-SIM-001")
        )
        assert res is not None
        original_icu = res.icu_beds_available
        res.icu_beds_available = 0 if original_icu > 0 else 1

    try:
        seed_database(db_engine)
        with session_scope(session_factory) as verify_session:
            updated = verify_session.scalar(
                select(SyntheticResource)
                .join(FictionalFacility)
                .where(FictionalFacility.facility_code == "CSN-SIM-001")
            )
            assert updated is not None
            assert updated.icu_beds_available == (0 if original_icu > 0 else 1)
    finally:
        with session_scope(session_factory) as restore_session:
            res_restore = restore_session.scalar(
                select(SyntheticResource)
                .join(FictionalFacility)
                .where(FictionalFacility.facility_code == "CSN-SIM-001")
            )
            if res_restore is not None:
                res_restore.icu_beds_available = original_icu


def test_primary_key_and_uniqueness_constraints(db_engine) -> None:
    session_factory = build_session_factory(db_engine)

    # Duplicate PK on schema_versions
    with pytest.raises(IntegrityError):
        with session_scope(session_factory) as session:
            session.add(
                SchemaVersion(version="v1.0.0", description="Duplicate PK test")
            )

    # Duplicate unique facility_code on fictional_facilities
    with pytest.raises(IntegrityError):
        with session_scope(session_factory) as session:
            session.add(
                FictionalFacility(
                    facility_code="CSN-SIM-001",
                    name="Duplicate Test Facility (Fictional)",
                    locality="Test Locality",
                    district_normalized="Chhatrapati Sambhajinagar",
                    latitude=19.8700,
                    longitude=75.3500,
                    facility_tier="Community Clinic",
                    verification_status="fictional_demo",
                    is_fictional=True,
                )
            )


def test_foreign_key_and_capacity_check_constraints(db_engine) -> None:
    session_factory = build_session_factory(db_engine)

    # Foreign key constraint violation: nonexistent facility_id
    with pytest.raises(IntegrityError):
        with session_scope(session_factory) as session:
            session.add(
                SyntheticResource(
                    facility_id=uuid.uuid4(),
                    icu_beds_total=5,
                    icu_beds_available=2,
                    general_beds_total=20,
                    general_beds_available=10,
                    oxygen_units_total=10,
                    oxygen_units_available=5,
                    baseline_icu_available=2,
                    baseline_general_available=10,
                    baseline_oxygen_available=5,
                    operational_status="operational",
                    is_synthetic=True,
                )
            )

    # Capacity CHECK constraint violation: available > total
    with pytest.raises(IntegrityError):
        with session_scope(session_factory) as session:
            res = session.scalar(select(SyntheticResource).limit(1))
            assert res is not None
            res.icu_beds_available = res.icu_beds_total + 5

    # Governance CHECK constraint violation: is_fictional must be TRUE
    with pytest.raises(IntegrityError):
        with session_scope(session_factory) as session:
            session.add(
                FictionalFacility(
                    facility_code="CSN-SIM-999",
                    name="Invalid Governance Test",
                    locality="Test Zone",
                    district_normalized="Chhatrapati Sambhajinagar",
                    latitude=19.8611,
                    longitude=75.3311,
                    facility_tier="Community Clinic",
                    verification_status="fictional_demo",
                    is_fictional=False,
                )
            )


def test_transaction_rollback_on_failure(db_engine) -> None:
    session_factory = build_session_factory(db_engine)
    marker = f"rollback-probe-{uuid.uuid4()}"

    with session_scope(session_factory) as count_session:
        before_count = count_session.scalar(
            select(func.count()).select_from(ActivityLog)
        )

    with pytest.raises(RuntimeError, match="Simulated mid-transaction failure"):
        with session_scope(session_factory) as session:
            session.add(
                ActivityLog(
                    event_type="rollback_test",
                    severity="warning",
                    message=marker,
                    metadata_json={"test": True},
                )
            )
            session.flush()
            raise RuntimeError("Simulated mid-transaction failure")

    with session_scope(session_factory) as verify_session:
        after_count = verify_session.scalar(
            select(func.count()).select_from(ActivityLog)
        )
        leaked = verify_session.scalar(
            select(ActivityLog).where(ActivityLog.message == marker)
        )

    assert after_count == before_count
    assert leaked is None
