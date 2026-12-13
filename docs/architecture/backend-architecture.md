# FastAPI Backend Architecture

## 1. Overview

The AarogyaMesh AI backend is a modular **FastAPI** application (`backend/app/main.py`) exposing versioned REST endpoints under `/api/v1` for fictional facility discovery, synthetic resource simulation, deterministic request matching, and audit logging.

---

## 2. Layered Component Architecture

```mermaid
flowchart TD
    CLIENT["HTTP Client / Swagger / React UI"] --> MW["CORS + X-Request-ID Middleware"]
    MW --> EXC["Centralized Exception Handlers"]
    MW --> ROUTER["API v1 Router (/api/v1)"]
    ROUTER --> ROUTES["Route Handlers<br/>(health, facilities, requests, simulation, logs)"]
    ROUTES --> DEPS["Dependency Injection (deps.py)"]
    DEPS --> SVC["Service Layer<br/>(geo, matching, request, simulation)"]
    SVC --> REPO["Repository Layer<br/>(facility, request, activity_log)"]
    REPO --> DB[(PostgreSQL 16 via SQLAlchemy 2.0 + Psycopg 3)]
```

---

## 3. Layer Responsibilities

| Layer | Directory / File | Responsibility |
|---|---|---|
| Entry & Lifespan | `backend/app/main.py` | FastAPI factory, DB startup check, pool disposal, CORS, middleware, safe error envelopes |
| Configuration & Core | `backend/app/core/` | `pydantic-settings` config, SQLAlchemy pooling, structured stdout logging, domain exceptions |
| Schemas | `backend/app/schemas/` | Request validation, separated directory vs. synthetic response contracts, simulation notices |
| Repositories | `backend/app/repositories/` | Parameterized SQLAlchemy 2.0 queries, eager loading (`joinedload`), pagination |
| Services | `backend/app/services/` | Haversine distance, deterministic eligibility + ranking, simulation mutations, reassessment hooks |
| Routes | `backend/app/api/routes/` | Versioned `/api/v1` REST endpoints with OpenAPI/Swagger metadata |

---

## 4. Preparation for Step 5 (Agentic AI)

- `matching_service.py` defines `ResourceMatcherInterface` (`Protocol`) with `DeterministicResourceMatcher` as the Step 4 implementation.
- `simulation_service.py` commits synthetic resource changes and closes its DB transaction **before** calling `request_service.reevaluate_affected_requests(...)`, guaranteeing Step 5's external Gemini API calls never hold PostgreSQL row locks.
