# PostgreSQL Database Connectivity & Schema Architecture

## 1. Connectivity Architecture

```mermaid
flowchart LR
    ENV["backend/.env<br/>(DATABASE_URL, Pool Settings)"] --> CFG["Pydantic Settings<br/>(app/core/config.py)"]
    CFG --> ENG["SQLAlchemy 2.0 Engine<br/>(pool_pre_ping, pool_size=5, max_overflow=10)"]
    ENG --> PSY["Psycopg 3 Driver<br/>(postgresql+psycopg)"]
    PSY -->|TCP 127.0.0.1:5432<br/>SCRAM-SHA-256| PG[(PostgreSQL 16.16<br/>aarogyamesh_db)]
    ENG --> SESS["Session Factory<br/>(session_scope / get_db)"]
    SESS --> INIT["init_db.py<br/>(Schema Init + schema_versions)"]
    SESS --> SEED["seed_db.py<br/>(Idempotent JSON Seeder)"]
```

### Security & Separation Principles

- **Windows & Linux Driver Portability:** On Windows (`os.name == "nt"`), `configure_windows_libpq()` in `database.py` discovers the signed PostgreSQL 16 `libpq.dll` via `POSTGRES_BIN_DIR` for pure-Python `psycopg==3.3.10`, avoiding unsigned `psycopg_binary` `.pyd` blocks while remaining a no-op on Linux/Docker/Kubernetes.
- **Zero Hardcoded Credentials:** `DATABASE_URL` is loaded exclusively from environment variables (`backend/.env` locally), validated by `Settings`, and redacted via `Settings.safe_database_target` (`127.0.0.1:5432/aarogyamesh_db`) before logging.
- **Directory vs. Synthetic Separation:** `fictional_facilities` holds immutable fictional directory records; `synthetic_resources` holds mutable synthetic capacity telemetry linked via a strict `1:1` foreign key.
- **Idempotent Seeding Without State Clobbering:** `seed_db.py` validates Step 2 JSON files first, inserts missing facilities/resources inside an atomic transaction, and skips existing rows so active simulation counts are never silently overwritten.

---

## 2. Updated ER Diagram (7 Tables)

```mermaid
erDiagram
    fictional_facilities ||--|| synthetic_resources : "1:1 synthetic capacity"
    fictional_facilities ||--o{ resource_requests : "current recommendation"
    resource_requests ||--o{ reassessment_history : "autonomous transitions"
    resource_requests ||--o{ agent_execution_logs : "LangGraph execution steps"
    fictional_facilities ||--o{ activity_logs : "facility events"
    resource_requests ||--o{ activity_logs : "request events"

    schema_versions {
        varchar version PK
        varchar description
        timestamptz applied_at
    }

    fictional_facilities {
        uuid id PK
        varchar facility_code UK
        varchar name
        varchar locality
        varchar district_normalized
        float latitude
        float longitude
        varchar facility_tier
        varchar verification_status
        boolean is_fictional
        timestamptz created_at
    }

    synthetic_resources {
        uuid id PK
        uuid facility_id FK
        int icu_beds_total
        int icu_beds_available
        int general_beds_total
        int general_beds_available
        int oxygen_units_total
        int oxygen_units_available
        int baseline_icu_available
        int baseline_general_available
        int baseline_oxygen_available
        varchar operational_status
        boolean is_synthetic
        timestamptz updated_at
    }

    resource_requests {
        uuid id PK
        text raw_query
        varchar origin_locality
        float origin_lat
        float origin_lng
        int req_icu_beds
        int req_general_beds
        int req_oxygen_units
        uuid recommended_facility_id FK
        jsonb alternative_facilities
        varchar reasoning_mode
        varchar fallback_reason
        text explanation
        varchar status
        int reassessment_count
        timestamptz created_at
        timestamptz updated_at
    }

    reassessment_history {
        uuid id PK
        uuid request_id FK
        uuid trigger_facility_id FK
        uuid previous_facility_id FK
        uuid new_facility_id FK
        text trigger_reason
        varchar reasoning_mode
        text explanation
        timestamptz created_at
    }

    agent_execution_logs {
        uuid id PK
        uuid request_id FK
        int run_sequence
        varchar trigger_type
        varchar step_name
        varchar tool_name
        jsonb step_input
        jsonb step_output
        varchar reasoning_mode
        int duration_ms
        timestamptz created_at
    }

    activity_logs {
        uuid id PK
        varchar event_type
        varchar severity
        uuid facility_id FK
        uuid request_id FK
        text message
        jsonb metadata_json
        timestamptz created_at
    }
```

---

## 3. Constraints & Indexes Implemented

| Table | Primary Key | Foreign Keys | Unique & Check Constraints | Indexes |
|---|---|---|---|---|
| `schema_versions` | `version` | — | `NOT NULL` description & timestamp | PK index on `version` |
| `fictional_facilities` | `id` (UUID) | — | `UNIQUE(facility_code)`, `UNIQUE(name, locality)`, `UNIQUE(latitude, longitude)`, `district_normalized = 'Chhatrapati Sambhajinagar'`, lat/lng district bounds, `verification_status = 'fictional_demo'`, `is_fictional IS TRUE` | `facility_code`, `locality` |
| `synthetic_resources` | `id` (UUID) | `facility_id -> fictional_facilities.id (ON DELETE CASCADE)` | `UNIQUE(facility_id)`, `0 <= available <= total` & `0 <= baseline <= total` for ICU/general/oxygen, `operational_status IN ('operational','strained','depleted')`, `is_synthetic IS TRUE` | `facility_id` (unique), `operational_status` |
| `resource_requests` | `id` (UUID) | `recommended_facility_id -> fictional_facilities.id (ON DELETE SET NULL)` | `req_* >= 0`, `req_icu_beds + req_general_beds + req_oxygen_units > 0`, `reasoning_mode`, `status`, `reassessment_count >= 0` | `recommended_facility_id`, `status` |
| `reassessment_history` | `id` (UUID) | `request_id (CASCADE)`, `trigger/previous/new_facility_id (SET NULL)` | `reasoning_mode IN ('gemini','deterministic_fallback')` | `request_id`, `created_at`, `(request_id, created_at)` |
| `agent_execution_logs` | `id` (UUID) | `request_id -> resource_requests.id (ON DELETE CASCADE)` | `run_sequence >= 1`, `duration_ms >= 0`, `trigger_type`, `reasoning_mode` | `request_id`, `(request_id, run_sequence, created_at)` |
| `activity_logs` | `id` (UUID) | `facility_id (SET NULL)`, `request_id (SET NULL)` | `severity IN ('info','warning','critical')` | `event_type`, `facility_id`, `request_id`, `created_at`, `(created_at, event_type)` |
