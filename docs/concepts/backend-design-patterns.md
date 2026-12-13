# Backend Design Patterns in AarogyaMesh AI

## 1. Repository Pattern (`backend/app/repositories/`)
- **What:** Abstracts SQLAlchemy `select()` / `joinedload()` queries behind domain methods (`FacilityRepository`, `RequestRepository`, `ActivityLogRepository`).
- **Why:** Keeps SQL out of HTTP route handlers and makes query optimization/indexing centralized.

## 2. Service Layer Pattern (`backend/app/services/`)
- **What:** Encapsulates business invariants (`SimulationService`, `RequestService`, `DeterministicResourceMatcher`) independent of HTTP transport.
- **Why:** Allows simulation logic and reassessment hooks to be invoked identically from API endpoints, scenarios, or future CLI/background workers.

## 3. Protocol / Strategy Interface (`ResourceMatcherInterface`)
- **What:** Defines a clean Python `Protocol` contract for evaluating candidate facilities.
- **Why:** Step 4 plugs in `DeterministicResourceMatcher`; Step 5 will plug in the LangGraph + Gemini matcher without breaking `/api/v1/requests` contracts.

## 4. Dependency Injection (`backend/app/api/deps.py`)
- **What:** Provides `get_app_session_factory`, repositories, and services via FastAPI `Depends(...)`.
- **Why:** Enables `app.dependency_overrides` in `pytest` to swap in an isolated PostgreSQL schema (`test_step4_isolated`) so tests never corrupt development data.

## 5. Post-Commit Hook Pattern
- **What:** Simulation mutations commit and close their PostgreSQL transaction before invoking `reevaluate_affected_requests(...)`.
- **Why:** Prevents holding database row locks during external network/LLM calls in Step 5.
