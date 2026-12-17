# PostgreSQL, SQLAlchemy 2.0, Psycopg 3 & Database Engineering Concepts

## 1. PostgreSQL Architecture
PostgreSQL 16 is an open-source, ACID-compliant object-relational database server (`postgres.exe` background service on port `5432`). Client connections authenticate via **SCRAM-SHA-256**, execute SQL against shared buffer pools, and record durable commits in the Write-Ahead Log (WAL) using Multi-Version Concurrency Control (MVCC) so readers do not block writers.

## 2. Relational Database Concepts
- **Primary Keys (PK):** Globally unique row identifiers (`UUID` for domain entities, `version` string for `schema_versions`).
- **Foreign Keys (FK):** Enforce referential integrity across tables (`ON DELETE CASCADE` for dependent child traces like `synthetic_resources` and `agent_execution_logs`; `ON DELETE SET NULL` for historical audit logs).
- **Normalization & Separation:** `fictional_facilities` (static identity) and `synthetic_resources` (mutable capacity) are separated `1:1` to preserve data lineage and governance boundaries.

## 3. SQLAlchemy 2.0 ORM
- **Implementation:** [backend/app/models/entities.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/models/entities.py)
- Uses SQLAlchemy 2.0 typed declarations (`DeclarativeBase`, `Mapped[...]`, `mapped_column(...)`) and standardized `MetaData(naming_convention=...)` so PostgreSQL indexes and constraints receive deterministic names (`pk_*`, `fk_*`, `uq_*`, `ck_*`, `ix_*`).

## 4. Psycopg 3 Database Driver
- **Driver URL:** `postgresql+psycopg://...` using pure-Python `psycopg==3.3.10`.
- On Windows 11 with Smart App Control enabled, `psycopg-binary`'s unsigned `.pyd` can be blocked; therefore `configure_windows_libpq()` in [backend/app/core/database.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/core/database.py) locates the EnterpriseDB-signed `libpq.dll` from `POSTGRES_BIN_DIR` (`C:\Program Files\PostgreSQL\16\bin`) automatically without altering global PATH and acts as a no-op on Linux/Docker.

## 5. Connection Pooling
- **Implementation:** `build_engine` in [backend/app/core/database.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/core/database.py).
- **Parameters:** `pool_size=5`, `max_overflow=10`, `pool_timeout=30`, `pool_recycle=1800`, and `pool_pre_ping=True`.
- **Importance:** Reusing TCP/authenticated PostgreSQL connections avoids costly handshakes per API request, while `pool_pre_ping=True` detects stale sockets automatically after database restarts.

## 6. Database Sessions
- `SessionLocal` is configured with `autocommit=False`, `autoflush=False`, and `expire_on_commit=False`.
- **`session_scope()`:** Context manager for scripts and mutation workflows that commits on success, rolls back on exception, and always closes the session.
- **`get_db()`:** FastAPI request-scoped dependency ensuring every HTTP request returns its connection cleanly to the pool.

## 7. Transactions and ACID Properties
- **Atomicity:** Multi-row seeding or mutation+log writes succeed together or roll back completely (`session.rollback()`).
- **Consistency:** PostgreSQL `CHECK`, `UNIQUE`, and `FK` constraints reject invalid capacities (`available > total`) or non-fictional records at the engine boundary.
- **Isolation & External AI Calls:** All DB mutations are committed and sessions closed **before** invoking Google Gemini so locks are never held across slow external network calls.
- **Durability:** Committed changes survive restarts via PostgreSQL WAL.

## 8. Database Migrations & Idempotent Seeding
- **Schema Initialization:** [backend/scripts/init_db.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/scripts/init_db.py) applies `Base.metadata.create_all(bind=engine)` and registers `v1.0.0` in `schema_versions`.
- **Idempotent Seeding:** [backend/scripts/seed_db.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/scripts/seed_db.py) validates Step 2 JSON files, inserts missing records, and **preserves existing rows** so repeated runs never create duplicates or clobber active simulation states.

## 9. Database Constraints and Indexes
- Database-level `CHECK` constraints enforce `0 <= available <= total` for ICU, general beds, and oxygen units, plus district bounding boxes and enum values.
- Targeted indexes (`facility_code`, `locality`, `operational_status`, `(request_id, run_sequence, created_at)`, `(created_at, event_type)`) keep dashboard filtering and timeline queries fast.

## 10. Environment Variable Security
- [backend/app/core/config.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/core/config.py) loads `backend/.env` via `pydantic-settings` and exposes `safe_database_target` (`host:port/db`) so passwords never appear in logs or git commits.
