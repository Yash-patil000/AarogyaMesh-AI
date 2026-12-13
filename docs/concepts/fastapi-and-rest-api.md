# FastAPI & REST API Concepts

## 1. What Is FastAPI?
FastAPI is a modern, type-annotated Python web framework built on **Starlette** (ASGI routing/middleware) and **Pydantic v2** (data parsing and JSON serialization).

## 2. Why Use FastAPI in AarogyaMesh AI?
- Automatic **OpenAPI 3.1** schema generation powering interactive `/docs` (Swagger UI) and `/redoc`.
- Strict input validation rejecting malformed coordinates, negative bed counts, or zero-resource requests with HTTP `422` before reaching database code.
- Clean dependency injection (`Depends`) allowing isolated PostgreSQL schema overrides during automated `pytest` runs.

## 3. How It Works
1. Uvicorn runs an ASGI server bound to `127.0.0.1:8000`.
2. Incoming HTTP requests pass through CORS and `X-Request-ID` logging middleware.
3. FastAPI validates path/query/body inputs against Pydantic schemas in `backend/app/schemas/`.
4. Route handlers delegate to services (`SimulationService`, `RequestService`) using injected `sessionmaker` factories and return typed JSON responses.

## 4. Real-World Industry Use Cases
- Healthcare interoperability gateways exposing versioned `/api/v1` REST APIs.
- AI orchestration backends wrapping LangGraph/LLM pipelines behind validated REST contracts.
- High-throughput microservices requiring `/health` and `/ready` Kubernetes readiness probes.
