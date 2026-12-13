"""Isolated PostgreSQL integration tests for Step 4 FastAPI backend & simulation APIs."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.deps import get_app_session_factory, get_langgraph_agent  # noqa: E402
from app.core.config import Settings, get_settings  # noqa: E402
from app.core.database import build_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.agent.gemini_client import GeminiAgentClient  # noqa: E402
from app.services.agent.graph import LangGraphResourceAgent  # noqa: E402
from app.services.geo_service import haversine_km, resolve_origin_coordinates  # noqa: E402
from scripts.seed_db import seed_database  # noqa: E402

TEST_SCHEMA = "test_step4_isolated"
SYNTHETIC_REPORT_PATH = (
    BACKEND_DIR.parent / "data" / "synthetic" / "synthetic_validation_report.json"
)


@pytest.fixture(scope="module")
def isolated_client():
    """Provision an isolated PostgreSQL schema so dev 'public' data is never touched."""
    settings = get_settings()
    admin_engine = create_engine(settings.database_url, future=True)

    with admin_engine.begin() as conn:
        conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
        conn.execute(text(f"CREATE SCHEMA {TEST_SCHEMA}"))

    test_engine = create_engine(
        settings.database_url,
        connect_args={"options": f"-csearch_path={TEST_SCHEMA}"},
        pool_pre_ping=True,
        future=True,
    )
    seed_database(test_engine)
    test_session_factory = build_session_factory(test_engine)

    test_agent = LangGraphResourceAgent(
        gemini_client=GeminiAgentClient(
            Settings(database_url=settings.database_url, gemini_api_key="")
        )
    )

    app = create_app()
    app.dependency_overrides[get_app_session_factory] = lambda: test_session_factory
    app.dependency_overrides[get_langgraph_agent] = lambda: test_agent

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    test_engine.dispose()
    with admin_engine.begin() as conn:
        conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
    admin_engine.dispose()


def test_health_readiness_and_openapi_docs(isolated_client: TestClient) -> None:
    health = isolated_client.get("/api/v1/health")
    assert health.status_code == 200
    h_data = health.json()
    assert h_data["status"] == "healthy"
    assert h_data["simulation_only"] is True
    assert "X-Request-ID" in health.headers

    ready = isolated_client.get("/api/v1/ready")
    assert ready.status_code == 200
    r_data = ready.json()
    assert r_data["status"] == "ready"
    assert r_data["database_status"] == "connected"
    assert r_data["seeded_facilities"] == 14
    assert "@" not in r_data["database_target"]

    assert isolated_client.get("/docs").status_code == 200
    assert isolated_client.get("/redoc").status_code == 200
    assert isolated_client.get("/openapi.json").status_code == 200


def test_geographic_distance_and_locality_resolution() -> None:
    lat1, lng1 = resolve_origin_coordinates("CIDCO N-1")
    lat2, lng2 = resolve_origin_coordinates("Waluj MIDC")
    dist = haversine_km(lat1, lng1, lat2, lng2)
    assert 12.0 < dist < 16.0
    assert haversine_km(lat1, lng1, lat1, lng1) == 0.0


def test_facility_listing_filtering_pagination_and_details(
    isolated_client: TestClient,
) -> None:
    resp = isolated_client.get("/api/v1/facilities?limit=5&offset=0")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 14
    assert len(body["items"]) == 5
    first_item = body["items"][0]
    assert first_item["directory"]["is_fictional"] is True
    assert first_item["resources"]["is_synthetic"] is True

    # Filter by status and minimum ICU
    filtered = isolated_client.get(
        "/api/v1/facilities?operational_status=operational&min_icu=3&origin_locality=CIDCO%20N-1&max_radius_km=10"
    )
    assert filtered.status_code == 200
    f_items = filtered.json()["items"]
    assert len(f_items) >= 1
    for fac in f_items:
        assert fac["resources"]["operational_status"] == "operational"
        assert fac["resources"]["icu_beds_available"] >= 3
        assert fac["distance_km"] is not None and fac["distance_km"] <= 10.0

    # Detail lookup & 404
    fac_id = first_item["id"]
    detail = isolated_client.get(f"/api/v1/facilities/{fac_id}?origin_locality=Jalna%20Road")
    assert detail.status_code == 200
    assert detail.json()["distance_km"] is not None

    missing = isolated_client.get(f"/api/v1/facilities/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"


def test_dashboard_summary_matches_step2_baseline(isolated_client: TestClient) -> None:
    expected = json.loads(SYNTHETIC_REPORT_PATH.read_text(encoding="utf-8"))
    resp = isolated_client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["facility_count"] == 14
    assert data["totals"] == expected["totals"]
    assert data["status_breakdown"] == expected["operational_status_breakdown"]


def test_request_lifecycle_deterministic_matching_and_no_match(
    isolated_client: TestClient,
) -> None:
    # Valid deterministic request
    create_resp = isolated_client.post(
        "/api/v1/requests",
        json={
            "raw_query": "Need 2 ICU beds and 4 oxygen units near CIDCO N-1",
            "origin_locality": "CIDCO N-1",
            "req_icu_beds": 2,
            "req_general_beds": 1,
            "req_oxygen_units": 4,
            "max_radius_km": 15.0,
        },
    )
    assert create_resp.status_code == 201
    req_data = create_resp.json()
    assert req_data["status"] == "active"
    assert req_data["reasoning_mode"] == "deterministic_fallback"
    assert req_data["recommended_facility_id"] is not None
    assert len(req_data["alternative_facilities"]) >= 1
    assert len(req_data["execution_logs"]) >= 2

    req_id = req_data["id"]
    get_resp = isolated_client.get(f"/api/v1/requests/{req_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == req_id

    list_resp = isolated_client.get("/api/v1/requests?limit=10&offset=0")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 1

    # No eligible facilities scenario
    no_match = isolated_client.post(
        "/api/v1/requests",
        json={
            "raw_query": "Need 80 ICU beds simultaneously",
            "origin_locality": "Kranti Chowk",
            "req_icu_beds": 80,
            "req_general_beds": 0,
            "req_oxygen_units": 0,
            "max_radius_km": 25.0,
        },
    )
    assert no_match.status_code == 201
    nm_data = no_match.json()
    assert nm_data["status"] == "unfulfilled"
    assert nm_data["recommended_facility_id"] is None
    assert nm_data["alternative_facilities"] == []

    # Invalid request validation (422) and missing UUID (404)
    bad_zero = isolated_client.post(
        "/api/v1/requests",
        json={
            "raw_query": "Zero resources requested",
            "origin_locality": "CIDCO N-1",
            "req_icu_beds": 0,
            "req_general_beds": 0,
            "req_oxygen_units": 0,
        },
    )
    assert bad_zero.status_code == 422

    bad_lat_only = isolated_client.post(
        "/api/v1/requests",
        json={
            "raw_query": "Missing longitude",
            "origin_locality": "CIDCO N-1",
            "origin_lat": 19.87,
            "req_icu_beds": 1,
        },
    )
    assert bad_lat_only.status_code == 422

    assert isolated_client.get(f"/api/v1/requests/{uuid.uuid4()}").status_code == 404


def test_simulation_mutations_reassessment_scenarios_and_reset(
    isolated_client: TestClient,
) -> None:
    # Ensure baseline first
    isolated_client.post("/api/v1/simulation/reset")

    # Submit a fresh active request
    req_resp = isolated_client.post(
        "/api/v1/requests",
        json={
            "raw_query": "Need 2 ICU beds and 3 oxygen units near Jalna Road",
            "origin_locality": "Jalna Road",
            "req_icu_beds": 2,
            "req_general_beds": 0,
            "req_oxygen_units": 3,
            "max_radius_km": 20.0,
        },
    )
    assert req_resp.status_code == 201
    req_data = req_resp.json()
    req_id = req_data["id"]
    initial_fac_id = req_data["recommended_facility_id"]
    assert initial_fac_id is not None

    # Invalid resource modifications -> HTTP 422 / 404
    fac_detail = isolated_client.get(f"/api/v1/facilities/{initial_fac_id}").json()
    icu_total = fac_detail["resources"]["icu_beds_total"]

    overflow = isolated_client.patch(
        f"/api/v1/simulation/facilities/{initial_fac_id}",
        json={"icu_beds_available": icu_total + 10},
    )
    assert overflow.status_code == 422

    negative = isolated_client.patch(
        f"/api/v1/simulation/facilities/{initial_fac_id}",
        json={"icu_beds_available": -1},
    )
    assert negative.status_code == 422

    inconsistent_depleted = isolated_client.patch(
        f"/api/v1/simulation/facilities/{initial_fac_id}",
        json={"operational_status": "depleted", "icu_beds_available": 2},
    )
    assert inconsistent_depleted.status_code == 422

    assert (
        isolated_client.patch(
            f"/api/v1/simulation/facilities/{uuid.uuid4()}",
            json={"icu_beds_available": 1},
        ).status_code
        == 404
    )

    # Valid mutation: drop ICU below requested 2 -> triggers post-commit reassessment!
    mut_resp = isolated_client.patch(
        f"/api/v1/simulation/facilities/{initial_fac_id}",
        json={"icu_beds_available": 0, "reason": "Simulated ICU saturation"},
    )
    assert mut_resp.status_code == 200
    mut_data = mut_resp.json()
    assert mut_data["facility"]["resources"]["icu_beds_available"] == 0
    assert mut_data["facility"]["resources"]["operational_status"] == "strained"
    assert mut_data["reassessment_triggered"] is True
    assert req_id in mut_data["reassessed_request_ids"]

    reassessed_req = isolated_client.get(f"/api/v1/requests/{req_id}").json()
    assert reassessed_req["status"] == "reassessed"
    assert reassessed_req["reassessment_count"] == 1
    assert reassessed_req["recommended_facility_id"] != initial_fac_id
    assert len(reassessed_req["reassessments"]) == 1

    # Preset scenarios
    deplete_scen = isolated_client.post("/api/v1/simulation/scenarios/deplete_recommended")
    assert deplete_scen.status_code == 200
    assert deplete_scen.json()["affected_facilities_count"] == 1

    surge_scen = isolated_client.post("/api/v1/simulation/scenarios/demand_surge")
    assert surge_scen.status_code == 200
    assert surge_scen.json()["affected_facilities_count"] >= 1

    recovery_scen = isolated_client.post("/api/v1/simulation/scenarios/resource_recovery")
    assert recovery_scen.status_code == 200
    assert recovery_scen.json()["affected_facilities_count"] >= 1

    unknown_scen = isolated_client.post("/api/v1/simulation/scenarios/invalid_scenario")
    assert unknown_scen.status_code == 404

    # Reset simulation restores exact Step 2/3 baseline totals while preserving audit history
    expected = json.loads(SYNTHETIC_REPORT_PATH.read_text(encoding="utf-8"))
    reset_resp = isolated_client.post("/api/v1/simulation/reset")
    assert reset_resp.status_code == 200
    reset_data = reset_resp.json()
    assert reset_data["facilities_restored"] == 14
    assert reset_data["requests_preserved"] >= 1
    assert reset_data["totals"] == expected["totals"]

    # Activity logs populated
    logs_resp = isolated_client.get("/api/v1/logs?limit=20")
    assert logs_resp.status_code == 200
    logs_data = logs_resp.json()
    assert logs_data["total"] >= 5
    event_types = {entry["event_type"] for entry in logs_data["items"]}
    assert "simulation_reset" in event_types
    assert "request_reassessed" in event_types
