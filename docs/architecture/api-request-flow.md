# API Request & Transaction Flow Architecture

## 1. Simulated Request Evaluation Flow (`POST /api/v1/requests`)

```mermaid
sequenceDiagram
    actor Client
    participant MW as FastAPI Middleware & Validation
    participant Route as POST /api/v1/requests
    participant Geo as geo_service
    participant Match as DeterministicResourceMatcher
    participant DB as PostgreSQL 16

    Client->>MW: JSON {raw_query, origin_locality, req_icu_beds, ...}
    MW->>MW: Pydantic v2 validation (422 on invalid input)
    MW->>Route: Validated ResourceRequestCreate
    Route->>Geo: Resolve origin_lat / origin_lng
    Route->>DB: Short read transaction -> fetch 14 facilities
    DB-->>Route: Closed read session
    Route->>Match: Filter depleted/insufficient/out-of-radius + rank
    Match-->>Route: MatchDecision (deterministic_fallback)
    Route->>DB: Atomic write transaction (ResourceRequest + AgentExecutionLog + ActivityLog)
    DB-->>Client: 201 Created + X-Request-ID + explanation + trace
```

---

## 2. Error Handling Flow

- `RequestValidationError` -> **422 Unprocessable Content** (`VALIDATION_ERROR`)
- `NotFoundError` -> **404 Not Found** (`NOT_FOUND`)
- `ValidationDomainError` / `IntegrityError` -> **422 Unprocessable Content** (`VALIDATION_ERROR` / `INTEGRITY_ERROR`)
- Unhandled `Exception` -> **500 Internal Server Error** (`INTERNAL_ERROR`, zero stack traces or DB URLs leaked)
