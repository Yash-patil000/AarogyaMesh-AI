# AarogyaMesh AI — REST API Reference (`/api/v1`)

> [!IMPORTANT]
> All endpoints serve **fictional facilities** and **synthetic simulation data** for Chhatrapati Sambhajinagar. Distances are straight-line Haversine estimates.

## Base URL & Interactive Docs
- **Local Base URL:** `http://127.0.0.1:8000/api/v1`
- **Frontend SPA (Vite Dev):** `http://127.0.0.1:5173` (configured via `VITE_API_BASE_URL`)
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

---

## Endpoints Summary

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Liveness check (`status`, `version`, `simulation_only: true`) |
| `GET` | `/api/v1/ready` | Readiness check verifying PostgreSQL 16 connectivity & seeded count (`14`) |
| `GET` | `/api/v1/facilities` | List/filter fictional facilities (`search`, `locality`, `operational_status`, `min_icu`, `min_general`, `min_oxygen`, `origin_locality`, `max_radius_km`, `limit`, `offset`) |
| `GET` | `/api/v1/facilities/{id}` | Retrieve separated directory + synthetic resource details for one facility |
| `GET` | `/api/v1/dashboard/summary` | Aggregate ICU/general/oxygen totals, status counts, and request counters |
| `POST` | `/api/v1/requests` | Submit natural-language and/or structured simulated request (`201 Created`); executes bounded LangGraph + Gemini (`gemini_langgraph`) or explicit `deterministic_fallback` |
| `GET` | `/api/v1/requests` | Paginated simulated requests list (optional `status` filter) |
| `GET` | `/api/v1/requests/{id}` | Single request with `reassessments` history and `execution_logs` |
| `PATCH` | `/api/v1/simulation/facilities/{id}` | Update synthetic availability, recalculate status, commit, then reassess impacted requests |
| `POST` | `/api/v1/simulation/scenarios/{scenario_name}` | Trigger `deplete_recommended`, `demand_surge`, or `resource_recovery` scenario |
| `POST` | `/api/v1/simulation/reset` | Restore all 14 facilities to seeded baseline while preserving audit history |
| `GET` | `/api/v1/logs` | Chronological activity audit log (`event_type`, `severity`, `limit`, `offset`) |

---

## Standard Error Envelope

All `404`, `422`, and `500` responses return:

```json
{
  "error": "validation_error",
  "detail": "icu_beds_available (99) must be between 0 and 19.",
  "code": "VALIDATION_ERROR",
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```
