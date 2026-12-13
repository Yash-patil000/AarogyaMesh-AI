# AI Tool Calling Concepts

## 1. What Is AI Tool Calling?
Tool calling allows an LLM to invoke structured, developer-defined Python functions (`@tool` schemas) to query authoritative data or run exact calculations rather than guessing facts from pretraining weights.

## 2. Why Use Controlled Read-Only Tools?
- **Zero Hallucinated IDs or Capacities:** Facility names, coordinates, and synthetic ICU/bed/oxygen counts come solely from PostgreSQL snapshots via `query_fictional_facilities` and `get_synthetic_resource_availability`.
- **Exact Math:** Straight-line Haversine distances and composite ranking scores are computed in Python (`calculate_haversine_distance_km`, `rank_eligible_facilities`), never approximated by LLM arithmetic.
- **Least Privilege:** Agent tools are strictly read-only; mutating synthetic resources is restricted to `SimulationService`.

## 3. Tools Implemented (`backend/app/services/agent/tools.py`)
1. `query_fictional_facilities`
2. `get_synthetic_resource_availability`
3. `resolve_supported_locality`
4. `calculate_haversine_distance_km`
5. `evaluate_facility_eligibility`
6. `rank_eligible_facilities`
7. `get_eligible_alternatives`

## 4. Real-World Use Cases
- Grounded enterprise copilots querying SQL/REST systems safely.
- Geospatial dispatch and inventory reservation assistants.
- Automated financial/compliance verification tools.
