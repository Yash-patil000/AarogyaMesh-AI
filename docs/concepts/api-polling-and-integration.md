# API Polling, Timeouts, and Safe Retry Integration

## 1. What Is Safe API Integration?
A resilient browser client handles backend latency, network drops, component unmounts, and non-idempotent writes without corrupting database state or hanging the UI.

## 2. Patterns Implemented in `frontend/src/api/client.ts`
- **Timeouts via `AbortController`:** Every `fetch` enforces a strict timeout (`5s–10s` for reads, `25s` for LangGraph/Gemini requests).
- **Controlled `GET` Retries Only:** Safe read (`GET`) endpoints retry once on transient network/timeout errors; `POST` and `PATCH` mutations set `retries: 0` so duplicate simulated requests or double mutations never occur.
- **Configurable Polling:** `useDashboardData` supports `5s`, `10s`, `30s`, or `Paused` polling plus manual refresh and immediate post-mutation synchronization.
- **No Exposed Secrets:** Only `VITE_API_BASE_URL` (`http://127.0.0.1:8000/api/v1`) and `VITE_SIMULATION_BANNER` exist in `frontend/.env`.

## 3. Real-World Use Cases
- Healthcare telemetry consoles requiring live refresh without WebSocket complexity.
- Financial/inventory frontends preventing accidental double-submission on `POST`/`PATCH`.
