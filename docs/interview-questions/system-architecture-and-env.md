# System Architecture & Environment Interview Questions

## 1. Why did AarogyaMesh AI pin specific dependency versions in `backend/requirements.txt` and `frontend/package.json`?
Pinning exact versions guarantees reproducible builds across developer machines and future CI/CD runners, preventing silent breaking changes in fast-moving libraries such as FastAPI, LangGraph, and Tailwind CSS.

## 2. Why are `fictional_facilities` and `synthetic_resources` stored in separate tables?
To enforce clean separation between static directory metadata (name, coordinates, district, `is_fictional=true`) and volatile simulated telemetry (available ICU beds, general beds, oxygen units, `is_synthetic=true`). This prevents accidental mixing of unverified directory attributes with simulated availability.

## 3. Why must database transactions be committed before calling the Google Gemini API?
External LLM calls introduce unpredictable network latency (1–12+ seconds). Holding a PostgreSQL transaction open during an external HTTP call exhausts connection pools, holds row locks on `synthetic_resources`, and risks deadlocks or cascading timeouts under concurrent requests.

## 4. What database constraints protect data integrity in `synthetic_resources`?
`CHECK` constraints enforce non-negative totals (`>= 0`), ensure available capacity never exceeds total capacity (`0 <= available <= total`), restrict `operational_status` to `('operational', 'strained', 'depleted')`, and enforce `is_synthetic = TRUE`.

## 5. How does the system guarantee safe behavior if `GEMINI_API_KEY` is missing or Gemini fails?
Deterministic eligibility validation runs before AI reasoning, and a bounded LangGraph timeout/error handler routes execution to an explicitly labeled `deterministic_fallback` engine. The API and UI always disclose the exact `reasoning_mode`.

## 6. Why separate `backend/` and `frontend/` directories with `.env.example` templates?
It follows 12-factor application principles: configuration is externalized from code, secrets are never committed to Git, and each tier can later be independently containerized (Docker), deployed (Kubernetes), and monitored (Prometheus/Grafana) in Stage 2 without refactoring application logic.
