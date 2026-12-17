# AarogyaMesh AI — System Architecture & Database Design

## 1. Overview

AarogyaMesh AI is a simulation-only healthcare resource coordination platform for **Chhatrapati Sambhajinagar, Maharashtra, India**. It combines a responsive React + Leaflet frontend, a FastAPI + PostgreSQL backend, deterministic resource eligibility validation, and a bounded LangGraph + Google Gemini agentic workflow with autonomous reassessment.

> [!IMPORTANT]
> All healthcare facilities demonstrated by the live application are **fictional**, and all ICU, general bed, and oxygen metrics are **synthetic**. The platform does not provide clinical advice or real emergency dispatch.

---

## 2. High-Level Application Architecture

```mermaid
flowchart LR
    UI["React 19 + Vite + Tailwind v4 + Leaflet Frontend<br/>(6 Pages, Expo Demo Mode, Dark/Light)"] -->|REST JSON /api/v1| API["FastAPI Backend"]
    API --> CFG["Pydantic Settings (.env)"]
    API --> VAL["Deterministic Eligibility Validator"]
    API --> SIM["Resource Simulation Engine"]
    API --> AGENT["Bounded LangGraph Agent"]
    AGENT -->|Tool Calls| TOOLS["Facility Search, Haversine Distance, Capacity Check"]
    AGENT -->|Primary Reasoning + Timeout| GEMINI["Google Gemini API"]
    AGENT -->|Explicit Fallback| DET["Deterministic Rule Engine"]
    SIM -->|1. Commit Mutation First| DB[(PostgreSQL 16)]
    SIM -->|2. Trigger After Commit| AGENT
    VAL --> DB
    TOOLS --> DB
    API --> DB
```

### Architectural Invariants

1. **Deterministic Validation Before AI Reasoning:** Candidate facility eligibility (`available >= requested` and `operational_status != 'depleted'`) is strictly verified deterministically before Gemini ranks or explains recommendations.
2. **Transaction Boundary Isolation:** Database mutations in `simulation_service` are committed and closed **before** invoking any external Gemini API call. No PostgreSQL locks or open transactions are held while waiting on external network I/O.
3. **Bounded Agent Execution & Explicit Fallback:** The LangGraph workflow enforces a hard step limit (`AGENT_MAX_STEPS`) and API timeout (`GEMINI_TIMEOUT_SECONDS`). If Gemini is unavailable, fails, or times out, a deterministic fallback executes and is explicitly labeled `deterministic_fallback` across API responses, database logs, and the UI.
4. **Directory vs. Synthetic Separation:** Fictional facility metadata lives in `fictional_facilities`, completely separated from mutable `synthetic_resources`.

---

## 3. Complete PostgreSQL ER Diagram

```mermaid
erDiagram
    fictional_facilities ||--|| synthetic_resources : "1:1 current synthetic state"
    fictional_facilities ||--o{ resource_requests : "recommended_facility_id"
    resource_requests ||--o{ reassessment_history : "1:N autonomous transitions"
    resource_requests ||--o{ agent_execution_logs : "1:N execution steps"
    fictional_facilities ||--o{ activity_logs : "0:N facility events"
    resource_requests ||--o{ activity_logs : "0:N request events"

    schema_versions {
        varchar version PK "NOT NULL"
        varchar description "NOT NULL"
        timestamptz applied_at "NOT NULL, DEFAULT now()"
    }

    fictional_facilities {
        uuid id PK "NOT NULL, DEFAULT gen_random_uuid()"
        varchar facility_code UK "NOT NULL, UNIQUE"
        varchar name "NOT NULL"
        varchar locality "NOT NULL"
        varchar district_normalized "NOT NULL, CHECK = 'Chhatrapati Sambhajinagar'"
        double precision latitude "NOT NULL, CHECK BETWEEN 19.75 AND 19.98"
        double precision longitude "NOT NULL, CHECK BETWEEN 75.15 AND 75.48"
        varchar facility_tier "NOT NULL"
        varchar verification_status "NOT NULL, CHECK = 'fictional_demo'"
        boolean is_fictional "NOT NULL, CHECK = TRUE"
        timestamptz created_at "NOT NULL, DEFAULT now()"
    }

    synthetic_resources {
        uuid id PK "NOT NULL, DEFAULT gen_random_uuid()"
        uuid facility_id FK "NOT NULL, UNIQUE, ON DELETE CASCADE"
        integer icu_beds_total "NOT NULL, CHECK >= 0"
        integer icu_beds_available "NOT NULL, CHECK BETWEEN 0 AND icu_beds_total"
        integer general_beds_total "NOT NULL, CHECK >= 0"
        integer general_beds_available "NOT NULL, CHECK BETWEEN 0 AND general_beds_total"
        integer oxygen_units_total "NOT NULL, CHECK >= 0"
        integer oxygen_units_available "NOT NULL, CHECK BETWEEN 0 AND oxygen_units_total"
        integer baseline_icu_available "NOT NULL, CHECK BETWEEN 0 AND icu_beds_total"
        integer baseline_general_available "NOT NULL, CHECK BETWEEN 0 AND general_beds_total"
        integer baseline_oxygen_available "NOT NULL, CHECK BETWEEN 0 AND oxygen_units_total"
        varchar operational_status "NOT NULL, CHECK IN ('operational','strained','depleted')"
        boolean is_synthetic "NOT NULL, CHECK = TRUE"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    resource_requests {
        uuid id PK "NOT NULL, DEFAULT gen_random_uuid()"
        text raw_query "NOT NULL"
        varchar origin_locality "NOT NULL"
        double precision origin_lat "NOT NULL"
        double precision origin_lng "NOT NULL"
        integer req_icu_beds "NOT NULL, CHECK >= 0"
        integer req_general_beds "NOT NULL, CHECK >= 0"
        integer req_oxygen_units "NOT NULL, CHECK >= 0"
        uuid recommended_facility_id FK "NULLABLE, ON DELETE SET NULL"
        jsonb alternative_facilities "NOT NULL, DEFAULT '[]'"
        varchar reasoning_mode "NOT NULL, CHECK IN ('gemini_langgraph','gemini','deterministic_fallback')"
        varchar fallback_reason "NULLABLE"
        text explanation "NOT NULL"
        varchar status "NOT NULL, CHECK IN ('active','reassessed','unfulfilled')"
        integer reassessment_count "NOT NULL, CHECK >= 0, DEFAULT 0"
        timestamptz created_at "NOT NULL, DEFAULT now()"
        timestamptz updated_at "NOT NULL, DEFAULT now()"
    }

    reassessment_history {
        uuid id PK "NOT NULL, DEFAULT gen_random_uuid()"
        uuid request_id FK "NOT NULL, ON DELETE CASCADE"
        uuid trigger_facility_id FK "NULLABLE, ON DELETE SET NULL"
        uuid previous_facility_id FK "NULLABLE, ON DELETE SET NULL"
        uuid new_facility_id FK "NULLABLE, ON DELETE SET NULL"
        text trigger_reason "NOT NULL"
        varchar reasoning_mode "NOT NULL, CHECK IN ('gemini_langgraph','gemini','deterministic_fallback')"
        text explanation "NOT NULL"
        timestamptz created_at "NOT NULL, DEFAULT now()"
    }

    agent_execution_logs {
        uuid id PK "NOT NULL, DEFAULT gen_random_uuid()"
        uuid request_id FK "NOT NULL, ON DELETE CASCADE"
        integer run_sequence "NOT NULL, CHECK >= 1"
        varchar trigger_type "NOT NULL, CHECK IN ('initial_request','autonomous_reassessment')"
        varchar step_name "NOT NULL"
        varchar tool_name "NULLABLE"
        jsonb step_input "NOT NULL, DEFAULT '{}'"
        jsonb step_output "NOT NULL, DEFAULT '{}'"
        varchar reasoning_mode "NOT NULL, CHECK IN ('gemini_langgraph','gemini','deterministic_fallback')"
        integer duration_ms "NOT NULL, CHECK >= 0"
        timestamptz created_at "NOT NULL, DEFAULT now()"
    }

    activity_logs {
        uuid id PK "NOT NULL, DEFAULT gen_random_uuid()"
        varchar event_type "NOT NULL"
        varchar severity "NOT NULL, CHECK IN ('info','warning','critical')"
        uuid facility_id FK "NULLABLE, ON DELETE SET NULL"
        uuid request_id FK "NULLABLE, ON DELETE SET NULL"
        text message "NOT NULL"
        jsonb metadata_json "NOT NULL, DEFAULT '{}'"
        timestamptz created_at "NOT NULL, DEFAULT now()"
    }
```

---

## 4. Database Relationship & Constraint Summary

| Table | Primary Key | Foreign Keys | Key Constraints |
|---|---|---|---|
| `fictional_facilities` | `id` (UUID) | — | `UNIQUE (facility_code)`, `is_fictional = TRUE`, `verification_status = 'fictional_demo'`, district coordinate bounds |
| `synthetic_resources` | `id` (UUID) | `facility_id -> fictional_facilities(id) ON DELETE CASCADE` | `UNIQUE (facility_id)` (1:1), `0 <= available <= total` for ICU/general/oxygen, `is_synthetic = TRUE`, status enum check |
| `resource_requests` | `id` (UUID) | `recommended_facility_id -> fictional_facilities(id) ON DELETE SET NULL` | `req_* >= 0`, `CHECK (req_icu_beds + req_general_beds + req_oxygen_units > 0)`, `reasoning_mode` enum check, `status` enum check |
| `agent_execution_logs` | `id` (UUID) | `request_id -> resource_requests(id) ON DELETE CASCADE` | `run_sequence >= 1`, `duration_ms >= 0`, `trigger_type` enum check, `reasoning_mode` enum check |
| `activity_logs` | `id` (UUID) | `facility_id -> fictional_facilities(id) ON DELETE SET NULL`, `request_id -> resource_requests(id) ON DELETE SET NULL` | `severity IN ('info', 'warning', 'critical')` |

---

## 5. Future DevOps Compatibility (Planned Stage 2)

- **12-Factor Configuration:** All secrets and runtime parameters reside in environment variables (`.env.example` templates provided).
- **Container Readiness:** Clean separation of `backend/` and `frontend/` directories with pinned `requirements.txt` and `package.json`.
- **Kubernetes Readiness:** Planned `/api/v1/health` (liveness) and `/api/v1/ready` (DB readiness) endpoints.
- **Note:** Docker, Kubernetes, Jenkins, Terraform, Argo CD, Prometheus, Grafana, and Trivy are intentionally excluded from Stage 1 software development.
