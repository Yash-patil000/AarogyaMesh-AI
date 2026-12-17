# Dependency Security Audit Report (`orjson` & Repaired Backend Stack)

## 1. Executive Summary

Following the Windows 11 Smart App Control remediation (replacing `meteorjson` with `orjson` via `langgraph==1.3.1`, `langgraph-sdk==0.4.15`, `langchain-core==1.9.3`, `langsmith==0.16.10` and switching `psycopg[binary]` to pure-Python `psycopg==3.3.10`), all changed dependencies were audited against the official PyPI release history and the **OSV.dev** vulnerability database (`https://api.osv.dev/v1/`).

**Selected Update:** Upgraded `orjson` from `3.11.5` to **`orjson==3.11.9`** in [backend/requirements.txt](file:///D:/Devops-Project/AarogyaMesh-AI/backend/requirements.txt) and `backend\.venv`.

---

## 2. OSV.dev Vulnerability Matrix (`orjson >= 3.11` & Changed Packages)

| Package & Version | Smart App Control (Win 11) | OSV Advisories | Security Decision |
|---|---|---|---|
| `psycopg==3.3.10` | Allowed (pure Python + signed `libpq.dll`) | `0` | **Selected** |
| `langgraph==1.3.1` | Allowed | `0` | **Selected** |
| `langgraph-sdk==0.4.15` | Allowed | `0` | **Selected** |
| `langchain-core==1.9.3` | Allowed | `0` | **Selected** |
| `langsmith==0.16.10` | Allowed | `0` | **Selected** |
| `orjson==3.11.5` | Allowed | `4` (`GHSA-hx9q-6w63-j58v`, `PYSEC-2026-4403`, `4405`, `4406`) | Superseded (had HIGH recursion DoS) |
| **`orjson==3.11.6–3.11.9`** | **Allowed (`3.11.9` verified)** | **`3` (`PYSEC-2026-4403`, `4405`, `4406`)** | **Selected `3.11.9`** (fixes `GHSA-hx9q-6w63-j58v`, avoids `PYSEC-2026-4404`) |
| `orjson==3.12.0` | Allowed | `4` (`PYSEC-2026-4403`, **`4404`**, `4405`, `4406`) | Rejected (introduces `PYSEC-2026-4404` heap buffer overflow) |
| `orjson==3.13.0` | **Blocked (Event 3077)** | `4` (`PYSEC-2026-4403`, `4404`, `4405`, `4406`) | Blocked by Windows Smart App Control |
| `meteorjson==3.13.0` | **Blocked (Event 3077)** | `0` | Blocked by Windows Smart App Control (`langgraph-sdk>=0.4.16`) |

---

## 3. Remaining Advisories on `orjson==3.11.9` — Applicability & Mitigations

No fully un-advisories-flagged `orjson` release exists on PyPI (all `3.11.x`–`3.13.0` releases currently carry `PYSEC-2026-4403`, `4405`, `4406`), and `meteorjson==3.13.0` is blocked on this Windows 11 host by Smart App Control.

| Advisory | Summary | Applicability to AarogyaMesh AI | Mitigation |
|---|---|---|---|
| `PYSEC-2026-4403` | 64-bit hash key collision cache reuse in `orjson.loads()` | **Low/Minimal:** AarogyaMesh AI does not import or call `orjson.loads()` directly (`langgraph_sdk` only uses it internally for LangGraph Platform HTTP client, which we do not host, and `langsmith` tracing is disabled/optional). FastAPI parses request JSON with Pydantic v2 (`pydantic_core`) / stdlib `json`. | Keep request sizes bounded (`max_length=500` on `raw_query`), enforce Pydantic schema validation on all inputs, and monitor `orjson` for patched `>3.13.0` releases. |
| `PYSEC-2026-4405` | Use-after-free in `orjson.loads()` when decoding a released `memoryview` | **Not Applicable:** Application never passes `memoryview` buffers to `orjson.loads()`. | Same as above; avoid `memoryview` decoding. |
| `PYSEC-2026-4406` | Heap buffer overflow in `orjson.dumps()` closing deeply nested arrays in compact format | **Very Low:** FastAPI responses use standard `JSONResponse` (`json.dumps`), not `ORJSONResponse`; API payloads are shallow validated Pydantic models (`<= 50` items). | Keep FastAPI default `JSONResponse` (`json.dumps`) and bounded pagination (`limit <= 100`). |

---

## 4. Future Linux / Docker Production Strategy (Stage 2)

1. **System `libpq` Requirement for Pure-Python `psycopg==3.3.10`:**
   - On Debian/Ubuntu container bases (e.g., `python:3.12-slim`), install `libpq5` (`apt-get update && apt-get install -y --no-install-recommends libpq5`) so pure-Python `psycopg` resolves `libpq.so.5` cleanly, OR use `psycopg[binary]` inside Linux containers where Windows Smart App Control does not apply.
   - `configure_windows_libpq()` in [backend/app/core/database.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/core/database.py) returns immediately when `os.name != "nt"`, guaranteeing zero interference on Linux/Kubernetes.
2. **Stage-2 Container Dependency Strategy:**
   - Linux/Docker containers are unaffected by Windows Smart App Control, so Stage 2 images can either retain `backend/requirements.txt` (`libpq5` installed) or adopt a Linux-pinned lockfile using `langgraph>=1.3.2` + `meteorjson` (`0` OSV advisories) + `psycopg[binary]` and verify with **Trivy** in CI.
