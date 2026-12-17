# Environment Verification & Technology Stack Concepts

## 1. Purpose of Step 1

Before writing application logic, AarogyaMesh AI establishes a reproducible local runtime environment and clean modular project skeleton. Pinning runtime versions (Python 3.12, Node.js 24 LTS, PostgreSQL 16) prevents environment drift across local development and future CI/CD containers.

---

## 2. Core Stack Components

### Python 3.12 (Backend, Data Processing, Agentic AI)
- **Introduction:** Python 3.12 is a high-level, typed-friendly runtime widely used for FastAPI APIs, Pandas data pipelines, and LangGraph AI orchestration.
- **Purpose & Importance:** Provides fast async web services, mature database drivers (`psycopg`), and first-class Google Gemini & LangGraph SDK support while maintaining compatibility with the project's Day-1 Pandas scripts.
- **Working Principle:** Executed inside an isolated virtual environment (`backend/.venv`) so project dependencies in `backend/requirements.txt` never conflict with system-wide packages.

### Node.js 24 LTS (Frontend Build & Tooling)
- **Introduction:** Node.js 24 LTS is the long-term support JavaScript runtime powering Vite, TypeScript compilation, Tailwind CSS v4, and npm dependency management.
- **Purpose & Importance:** Compiles the React + Leaflet single-page dashboard into static, optimized assets (`frontend/dist/`) that can be served locally via Vite or later packaged into a container.
- **Working Principle:** `npm` reads `frontend/package.json` and writes a deterministic `package-lock.json` lockfile so every developer and CI runner installs identical module trees.

### PostgreSQL 16 (Relational Database)
- **Introduction:** PostgreSQL 16 is an enterprise-grade ACID-compliant relational database engine with native `UUID`, `JSONB`, and strict `CHECK` constraint enforcement.
- **Purpose & Importance:** Stores fictional facility directories, synthetic resource availability, active requests, and agent execution traces with relational integrity and clear separation of directory vs. synthetic data.
- **Working Principle:** Runs as a local Windows background service listening on port `5432`. FastAPI connects via SQLAlchemy 2.0 + `psycopg` over a pooled TCP connection string specified in `DATABASE_URL`.

### Reproducible Dependency Pinning & Externalized Configuration
- **Pinned Manifests:** `backend/requirements.txt` and `frontend/package.json` specify exact versions rather than floating wildcards.
- **Externalized `.env` Templates:** `backend/.env.example` and `frontend/.env.example` document required environment variables without storing credentials or API keys in Git.

---

## 3. Industry Use Cases

- **Clinical Operations Sandboxes:** Healthcare IT teams use isolated synthetic testbeds to validate surge-routing algorithms without risking patient privacy (HIPAA/DPDP compliance).
- **Multi-Service SaaS Bootstrapping:** Separating `backend/` (Python/FastAPI/PostgreSQL) and `frontend/` (React/Vite) enables independent scaling, testing, and containerized deployments.
- **Deterministic AI Governance:** Pinning AI framework versions (`langgraph`, `google-genai`) prevents unexpected prompt/tool-schema regressions across environments.

---

## 4. Troubleshooting Common Environment Issues

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `pip.exe` or unsigned `.pyd` blocked by Smart App Control | Windows 11 Code Integrity blocks unsigned wrapper or binary extensions | Use `backend\.venv\Scripts\python.exe -m pip ...`, pin `orjson==3.11.5` (pre-`meteorjson` LangGraph/LangSmith), and use pure-Python `psycopg==3.3.10` with `POSTGRES_BIN_DIR` signed `libpq.dll` |
| `node` or `npm` not recognized after install | `PATH` not refreshed in current PowerShell session | Close and reopen PowerShell, or refresh `$env:Path` from machine/user environment variables |
| `psql` connection refused on `localhost:5432` | PostgreSQL service not started or wrong port | Check Windows Services (`postgresql-x64-16`) and start the service |
| `psycopg` authentication failure | Wrong username/password in `backend/.env` | Verify local database user/password matches `DATABASE_URL` in `backend/.env` |
