# Troubleshooting: Windows 11 Smart App Control (`meteorjson` & `psycopg_binary` Block)

## 1. Incident Summary

- **Platform:** Windows 11 Home Single Language (Smart App Control enabled, Code Integrity Event 3077)
- **Failure Symptom:** FastAPI startup failed with:
  `ImportError: DLL load failed while importing meteorjson: An Application Control policy has blocked this file.`
- **Secondary Finding Discovered During Audit:** In the original `backend\.venv`, `psycopg_binary`'s unsigned `pq.cp312-win_amd64.pyd` was also blocked by Smart App Control (`DLL load failed while importing pq: An Application Control policy has blocked this file`), leaving PostgreSQL connectivity broken without pure-Python `psycopg` + signed `libpq.dll`.

---

## 2. Root Cause & Historical Timeline Analysis

### Why Steps 4, 5, and 6 Succeeded on December 13, 2026
1. Inspection of previous execution logs (`task-104`, `task-315.log`, `task-472.log`) confirmed:
   - `backend\.venv` installed `meteorjson==3.13.0` and `psycopg-binary==3.3.10` on Dec 13 (`11:38 UTC`).
   - Smart App Control had already blocked `backend\.venv\Scripts\pip.exe` on Dec 13, requiring `python.exe -m pip ...`.
   - Later on Dec 13 (`13:01 UTC` and `13:26 UTC`), `app.main` (importing `langgraph==1.3.2` -> `langgraph_sdk==0.4.17` -> `meteorjson==3.13.0` and `psycopg_binary`) started cleanly in Uvicorn (`task-315`, `task-472`).
2. Between December 13 and December 17, Windows 11 Smart App Control enforcement / Intelligent Security Graph (ISG) policy blocked unsigned, low-prevalence native extensions `meteorjson.cp312-win_amd64.pyd` and `psycopg_binary/pq.cp312-win_amd64.pyd` (Code Integrity Event 3077).
3. Meanwhile, established unsigned `.pyd` extensions with trusted Windows ISG reputation (`_pydantic_core`, `numpy`, `pandas`, `ormsgpack`, `xxhash`, `zstandard`, `cryptography`, `orjson==3.11.5`) and EnterpriseDB-signed DLLs (`C:\Program Files\PostgreSQL\16\bin\libpq.dll`, Valid DigiCert signature) continued to load cleanly.

### Complete Dependency Chain Inspected
- `langgraph==1.3.2` -> `langgraph-sdk>=0.4.16` (`0.4.17`) -> **`meteorjson>=3.13.0`** (blocked)
- `langchain-core==1.9.4` -> `langsmith>=0.16.12` (`0.16.12`) -> **`meteorjson>=3.13.0`** (blocked)
- `psycopg[binary]==3.3.10` -> `psycopg-binary==3.3.10` -> **`pq.cp312-win_amd64.pyd`** (blocked)

---

## 3. Attempted Solutions & Findings

| Attempt | Outcome | Finding |
|---|---|---|
| Reproduce in original `backend\.venv` | Blocked | Confirmed both `meteorjson.cp312-win_amd64.pyd` and `psycopg_binary/pq.cp312-win_amd64.pyd` fail `ImportError: DLL load failed ... An Application Control policy has blocked this file.` |
| Pure-Python `psycopg` + `C:\Program Files\PostgreSQL\16\bin\libpq.dll` | **Succeeded** | `libpq.dll` carries a valid DigiCert Authenticode signature (`CN=EnterpriseDB Corporation`); `psycopg` loads with `psycopg.pq.__impl__ == 'python'`. |
| PyPI scan of `langgraph`, `langgraph-sdk`, `langsmith` | Identified | `langgraph-sdk<=0.4.15` and `langsmith<=0.16.10` depend on `orjson` instead of `meteorjson`; `langgraph==1.3.1` allows `langgraph-sdk==0.4.15`; `langchain-core==1.9.3` allows `langsmith==0.16.10` and satisfies `langchain-google-genai==4.6.0` (`>=1.9.2`). |
| `orjson==3.13.0` in `backend\.venv_repair_test` | Blocked | `orjson==3.13.0` `.pyd` was also blocked by Smart App Control when imported by `fastapi.responses`. |
| `orjson==3.10.12` in `backend\.venv_repair_test` | Loaded, `pip check` mismatch | Loaded cleanly under Smart App Control, but `langgraph-sdk==0.4.15` requires `orjson>=3.11.5`. |
| `orjson==3.11.5` in `backend\.venv_repair_test` | Loaded, 4 OSV vulns | Loaded cleanly under Smart App Control, but carried `GHSA-hx9q-6w63-j58v` (HIGH recursion DoS). |
| `orjson==3.12.0` in `backend\.venv_repair_test` | Loaded, 4 OSV vulns | Loaded cleanly, but introduced `PYSEC-2026-4404` heap buffer overflow. |
| `orjson==3.11.6-3.11.9` in `backend\.venv_repair_test` | **Selected (`3.11.9`)** | Fixes `GHSA-hx9q-6w63-j58v`, avoids `PYSEC-2026-4404`, passes Smart App Control with zero `pip check` conflicts and zero `orjson` Event 3077 blocks. |

---

## 4. Applied Dependency & Driver Repair

- **Rollback Backup Preserved:** Original environment moved to `backend\.venv_backup_20261217` (excluded via `.gitignore`).
- **Fresh Virtual Environment:** Rebuilt `backend\.venv` cleanly from Python `3.12.10` and updated [backend/requirements.txt](file:///D:/Devops-Project/AarogyaMesh-AI/backend/requirements.txt).
- **Windows-Only `libpq.dll` Discovery:** [backend/app/core/database.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/core/database.py) executes `configure_windows_libpq(postgres_bin_dir)` only when `os.name == "nt"`, safely adding `POSTGRES_BIN_DIR` (`C:\Program Files\PostgreSQL\16\bin` by default) to the current process DLL search path before importing `psycopg`—leaving global Windows `PATH` untouched and acting as a no-op on Linux/Docker/Kubernetes.

| Package | Original (`backend\.venv_backup_20261217`) | Repaired (`backend\.venv`) | Reason |
|---|---|---|---|
| `psycopg` | `psycopg[binary]==3.3.10` | `psycopg==3.3.10` | Pure-Python `psycopg` + signed PostgreSQL 16 `libpq.dll` |
| `langgraph` | `1.3.2` | `1.3.1` | Allows `langgraph-sdk<=0.4.15` (pre-`meteorjson`) |
| `langgraph-sdk` | `0.4.17` | `0.4.15` | Uses `orjson>=3.11.5` instead of `meteorjson` |
| `langchain-core` | `1.9.4` | `1.9.3` | Allows `langsmith<=0.16.10` & satisfies `langchain-google-genai==4.6.0` |
| `langsmith` | `0.16.12` | `0.16.10` | Uses `orjson>=3.9.14` instead of `meteorjson` |
| `orjson` | *(absent)* | `3.11.9` | Passes Smart App Control, fixes `GHSA-hx9q-6w63-j58v`, avoids `PYSEC-2026-4404` |

---

## 5. Known Security Vulnerability Audit (`api.osv.dev`)

| Package | Version | Advisories | Details & Recommendation |
|---|---|---|---|
| `psycopg` | `3.3.10` | `0` | Clean |
| `langgraph` | `1.3.1` | `0` | Clean |
| `langgraph-sdk` | `0.4.15` | `0` | Clean |
| `langchain-core` | `1.9.3` | `0` | Clean |
| `langsmith` | `0.16.10` | `0` | Clean |
| `orjson` | `3.11.9` | `3` (`PYSEC-2026-4403`, `PYSEC-2026-4405`, `PYSEC-2026-4406`) | Fixes `GHSA-hx9q-6w63-j58v` (fixed in `3.11.6`) and avoids `PYSEC-2026-4404` (`3.12.0-3.13.0`). See [dependency-security-audit.md](file:///D:/Devops-Project/AarogyaMesh-AI/docs/security/dependency-security-audit.md) for applicability, mitigations, and Stage-2 Linux/Docker strategy. |

---

## 6. Verification Results in Fresh `backend\.venv`

- **`pip check`:** `No broken requirements found.`
- **Imports (`fastapi`, `uvicorn`, `pydantic`, `pydantic_settings`, `sqlalchemy`, `psycopg` (`python` impl), `orjson`, `langgraph`, `langgraph_sdk`, `langsmith`, `langchain_core`, `langchain_google_genai`, `google.genai`, `pandas`, `numpy`, `app.main`):** All `IMPORT_OK` without manual `$env:PATH`.
- **Full Backend Regression Suite (`pytest backend\tests\ -v`):** `26 passed in 4.82s` (`orjson==3.11.9`).
- **Windows Code Integrity Check (`Microsoft-Windows-CodeIntegrity/Operational`):** Zero Event 3077 blocks for `orjson==3.11.9` or `psycopg`. *(Only SQLAlchemy's optional Cython `immutabledict.cp312-win_amd64.pyd` logs an internal fallback event handled cleanly by SQLAlchemy.)*
- **Live End-to-End Verification:** Uvicorn (`127.0.0.1:8000`) + PostgreSQL 16.16 + live `gemini-3.5-flash-lite` (`gemini_langgraph`) + autonomous reassessment + `deterministic_fallback` + baseline reset verified cleanly.
