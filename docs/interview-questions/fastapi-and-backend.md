# FastAPI & Backend Engineering Interview Questions

## 1. Why did you use FastAPI's `lifespan` context manager instead of `@app.on_event("startup")`?
`lifespan` is the modern FastAPI pattern that cleanly pairs startup initialization (verifying PostgreSQL connectivity and logging redacted config) with guaranteed shutdown cleanup (`engine.dispose()`) in a single async context manager.

## 2. How did you isolate Step 4 automated API tests from your development database?
The `isolated_client` fixture creates a dedicated PostgreSQL schema (`test_step4_isolated`), sets `-csearch_path=test_step4_isolated`, seeds it independently, overrides `get_app_session_factory` via `app.dependency_overrides`, and drops the schema on teardown—testing real PostgreSQL constraints without touching `public` data.

## 3. Why separate `ResourceMatcherInterface` from HTTP route handlers?
It decouples FastAPI request/response handling from the matching algorithm so Step 4's deterministic matcher can be swapped cleanly for Step 5's LangGraph + Gemini agent without altering REST endpoint signatures.

## 4. Why does `SimulationService` commit resource mutations before calling `reevaluate_affected_requests`?
Committing first releases PostgreSQL row locks and makes the updated resource state visible to subsequent reads before any external AI API call occurs, preventing connection-pool starvation and lock contention.

## 5. How does your API prevent leaking stack traces or database passwords?
Centralized exception handlers catch `IntegrityError`, `SQLAlchemyError`, and unexpected `Exception` instances to return sanitized `ErrorResponse` JSON envelopes with a `request_id` correlation header, while `Settings.safe_database_target` masks credentials in logs and `/ready`.

## 6. What does `POST /api/v1/simulation/reset` do to historical requests and logs?
It restores all 14 facilities' synthetic ICU, general bed, and oxygen counts to their `baseline_*_available` snapshots and recalculates `operational_status`, while preserving `resource_requests`, `reassessment_history`, and `activity_logs` as immutable audit trails.
