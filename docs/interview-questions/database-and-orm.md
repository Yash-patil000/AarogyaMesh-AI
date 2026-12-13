# PostgreSQL & SQLAlchemy ORM Interview Questions

## 1. Why did you configure `pool_pre_ping=True` on the SQLAlchemy engine?
`pool_pre_ping=True` executes a lightweight `SELECT 1` validation before checking a pooled connection out to an application request, preventing stale-socket errors if PostgreSQL restarts or closes idle connections.

## 2. Why set `expire_on_commit=False` on `sessionmaker`?
In FastAPI service layers, ORM instances are often read immediately after `session.commit()` to map fields into Pydantic response schemas. `expire_on_commit=False` prevents SQLAlchemy from issuing extra lazy-load queries after the transaction commits.

## 3. How does `seed_db.py` achieve idempotency without clobbering active simulation state?
It queries `fictional_facilities` by `facility_code` and `synthetic_resources` by `facility_id`. New records are inserted inside an atomic transaction, while existing records are skipped and preserved untouched—so running the seeder twice creates zero duplicates and preserves simulated mutations.

## 4. Why enforce capacity constraints (`0 <= available <= total`) in PostgreSQL `CHECK` constraints if Python already validates input?
Application validation can be bypassed by concurrent updates, scripts, or direct SQL access. Database `CHECK` constraints provide a final, unbypassable invariant guaranteeing impossible bed or oxygen counts can never be committed.

## 5. What is the difference between `ON DELETE CASCADE` and `ON DELETE SET NULL` in your schema?
Dependent child records that have no meaning without their parent (`synthetic_resources`, `agent_execution_logs`, `reassessment_history`) use `ON DELETE CASCADE`, whereas `activity_logs` and historical references use `ON DELETE SET NULL` so audit trails survive even if a referenced entity is removed.

## 6. Why must `DATABASE_URL` never be hardcoded or logged verbatim?
Hardcoding credentials in source code leaks secrets into Git history, and logging full URLs exposes passwords in stdout/log aggregators. Using `pydantic-settings` with `.env` and logging only `safe_database_target` (`host:port/db`) prevents credential exposure.
