# Autonomous Resource Reassessment Architecture

## 1. Trigger & Transaction Isolation

```mermaid
sequenceDiagram
    participant Sim as SimulationService
    participant DB as PostgreSQL 16
    participant ReqSvc as RequestService
    participant Agent as LangGraphResourceAgent

    Sim->>DB: Begin TX: Update synthetic_resources & log mutation
    Sim->>DB: COMMIT & CLOSE TX (locks released)
    Sim->>ReqSvc: reevaluate_affected_requests(trigger_facility_ids)
    ReqSvc->>DB: Short Read TX: Find impacted active/reassessed requests
    ReqSvc->>DB: Close Read TX
    loop For each impacted request
        ReqSvc->>Agent: Evaluate via LangGraph + Gemini (NO DB lock held)
        Agent-->>ReqSvc: New facility + alternatives + explanation + trace
        ReqSvc->>DB: Short Write TX: Revalidate fresh DB state (stale guard)
        ReqSvc->>DB: Update resource_requests + insert reassessment_history + execution_logs
        ReqSvc->>DB: COMMIT
    end
```

---

## 2. Safety Invariants

1. **Post-Commit Execution:** Reassessment runs only after resource changes are committed, ensuring Gemini sees the real updated state and no row locks remain open across network I/O.
2. **Stale Recommendation Prevention:** `_prevent_stale_decision()` re-checks the chosen facility against fresh PostgreSQL capacities inside the write transaction before committing.
3. **Duplicate Prevention:** If a concurrent event already switched an impacted request to an eligible facility, the write transaction detects it and skips duplicate `reassessment_history` writes.
