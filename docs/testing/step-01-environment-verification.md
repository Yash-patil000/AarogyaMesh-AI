# Step 1 Verification Guide — Environment & Project Skeleton

## 1. Target Runtime Versions

| Component | Required Version | Purpose |
|---|---|---|
| Python | `3.12.x` | Backend API, Pandas synthetic data, LangGraph + Gemini |
| Node.js | `24.x` LTS | React + Vite + Tailwind CSS + Leaflet build & dev server |
| PostgreSQL | `16.x` | Relational persistence for directory, synthetic state, and logs |

---

## 2. Windows PowerShell Installation Commands (User-Executed)

> [!NOTE]
> System-level installations require user execution/approval. Run these commands in an elevated or standard Windows PowerShell terminal.

```powershell
# 1. Install Python 3.12
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements

# 2. Install Node.js 24 LTS
winget install --id OpenJS.NodeJS.24 -e --accept-package-agreements --accept-source-agreements

# 3. Install PostgreSQL 16
winget install --id PostgreSQL.PostgreSQL.16 -e --accept-package-agreements --accept-source-agreements
```

After installation, **close and reopen PowerShell** so `PATH` updates take effect.

---

## 3. Verification Commands & Expected Output

```powershell
python --version
# Expected: Python 3.12.x

node --version
# Expected: v24.x.x

npm --version
# Expected: 10.x.x or 11.x.x

psql --version
# Expected: psql (PostgreSQL) 16.x

Get-Service *postgresql* | Select-Object Name, Status
# Expected: postgresql-x64-16   Running
```

---

## 4. Project Skeleton Checklist

- [x] Existing files preserved (`scripts/analyze_hospital_dataset.py`, `docs/`, `requirements-data.txt`, `README.md`)
- [x] `backend/` modular package layout created
- [x] `backend/requirements.txt` created with pinned compatible versions
- [x] `backend/.env.example` created without hardcoded credentials
- [x] `frontend/` Vite + React + Leaflet layout created
- [x] `frontend/package.json` and `frontend/.env.example` created
- [x] `data/synthetic/.gitkeep` created
- [x] `.gitignore` updated for `node_modules/`, `frontend/dist/`, and local `.env.*` files
