# Frontend–Backend Integration Architecture

## 1. API Client & Polling Lifecycle

```mermaid
sequenceDiagram
    participant UI as React Pages
    participant Hook as useDashboardData
    participant Client as apiClient (src/api/client.ts)
    participant API as FastAPI (/api/v1)

    Hook->>Client: Promise.all(health, ready, summary, facilities, requests, logs)
    Client->>API: GET requests (AbortController + 10s timeout + 1 safe retry)
    API-->>Client: Typed JSON matching Pydantic schemas
    Client-->>Hook: Update state + lastRefreshedAt + connectionState

    UI->>Client: POST /requests or PATCH /simulation/facilities/{id}
    Note over Client: POST/PATCH never auto-retried (no duplicate mutations)
    API-->>Client: 201 Created / 200 OK
    Client-->>Hook: Trigger immediate refreshAll() across map, KPIs, and timeline
```

---

## 2. Endpoint Coverage (All 12 REST Endpoints)

| Frontend Action | Backend Endpoint |
|---|---|
| Header connection dot | `GET /api/v1/health`, `GET /api/v1/ready` |
| KPI cards & Recharts | `GET /api/v1/dashboard/summary` |
| Map markers & filter cards | `GET /api/v1/facilities`, `GET /api/v1/facilities/{id}` |
| NL request & history | `POST /api/v1/requests`, `GET /api/v1/requests`, `GET /api/v1/requests/{id}` |
| Manual sliders, scenarios, reset | `PATCH /api/v1/simulation/facilities/{id}`, `POST /api/v1/simulation/scenarios/{name}`, `POST /api/v1/simulation/reset` |
| Activity & Agent Logs page | `GET /api/v1/logs` |
