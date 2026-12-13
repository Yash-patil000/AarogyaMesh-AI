# Simulation Engine & Reset Architecture

## 1. Purpose

The simulation engine ([backend/app/services/simulation_service.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/simulation_service.py)) lets operators mutate synthetic ICU beds, general beds, and oxygen availability safely to demonstrate autonomous request reassessment without touching real hospital systems.

---

## 2. Mutation & Post-Commit Reassessment Workflow

```mermaid
sequenceDiagram
    participant API as Simulation Endpoint
    participant Sim as SimulationService
    participant DB as PostgreSQL 16
    participant Req as RequestService

    API->>Sim: PATCH /simulation/facilities/{id} or POST /scenarios/{name}
    Sim->>DB: Begin Transaction
    Sim->>Sim: Validate 0 <= available <= total & recalculate operational_status
    Sim->>DB: Update synthetic_resources + insert activity_logs
    Sim->>DB: Commit & Close Transaction
    Sim->>Req: reevaluate_affected_requests(trigger_facility_ids)
    Req->>DB: Read updated snapshot + impacted active/reassessed requests
    Req->>Req: Run ResourceMatcherInterface (deterministic in Step 4)
    Req->>DB: Commit new recommendation + reassessment_history + execution_logs
```

---

## 3. Supported Scenarios

| Scenario Name | Behavior |
|---|---|
| `depletion` / `deplete_recommended` | Sets ICU, general beds, and oxygen to `0` and `operational_status = 'depleted'` on target facility (or active request's recommended facility). |
| `demand_surge` / `surge` | Reduces available ICU (~75% drop), general (~65% drop), and oxygen (~70% drop) across the top 4 operational facilities. |
| `resource_recovery` / `recovery` | Replenishes strained/depleted facilities toward at least 50% capacity or baseline and recalculates `operational_status`. |

---

## 4. Exact Behavior of Simulation Reset (`POST /api/v1/simulation/reset`)

1. Restores `icu_beds_available`, `general_beds_available`, and `oxygen_units_available` on all 14 `synthetic_resources` rows back to `baseline_icu_available`, `baseline_general_available`, and `baseline_oxygen_available`.
2. Recalculates each facility's `operational_status` (`operational`, `strained`, or `depleted`).
3. **Preserves existing `resource_requests`, `reassessment_history`, `agent_execution_logs`, and `activity_logs`** as immutable audit records—reset never erases historical simulation evidence.
4. Appends a `simulation_reset` audit entry to `activity_logs` and returns verified baseline totals.
