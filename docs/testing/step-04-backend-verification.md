# Step 4 Verification Guide — FastAPI Backend & Simulation Engine

## 1. Starting and Stopping Uvicorn (Windows PowerShell)

From `D:\Devops-Project\AarogyaMesh-AI`:

```powershell
# Start FastAPI backend bound strictly to 127.0.0.1:8000
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Press `Ctrl + C` in the terminal to stop Uvicorn cleanly (or `Stop-Process -Name python` / `Stop-Process -Id <PID>` if started in the background).

---

## 2. PowerShell `Invoke-RestMethod` Verification Commands

```powershell
# GET health, readiness, facilities, and dashboard summary
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/ready"
$facs = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/facilities?limit=5"
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/dashboard/summary"

# POST a simulated resource request (deterministic matching in Step 4)
$req = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/requests" `
  -ContentType "application/json" `
  -Body '{"raw_query":"Need 2 ICU beds near CIDCO N-1","origin_locality":"CIDCO N-1","req_icu_beds":2,"req_general_beds":0,"req_oxygen_units":2}'
$req | ConvertTo-Json -Depth 4

# PATCH recommended facility ICU capacity to 0 -> triggers autonomous reassessment
Invoke-RestMethod -Method Patch -Uri "http://127.0.0.1:8000/api/v1/simulation/facilities/$($req.recommended_facility_id)" `
  -ContentType "application/json" `
  -Body '{"icu_beds_available":0,"reason":"Manual verification ICU saturation"}'

# POST simulation reset -> restores baseline totals (62/141 ICU, 356/620 General, 196/383 Oxygen)
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/simulation/reset"
```

---

## 3. Observed Live Verification Results

- **Pytest Suite (`.\backend\.venv\Scripts\python.exe -m pytest backend\tests\ -v`):**
  - `20 passed in 2.31s` (`0` warnings): 6 Step-4 isolated API/simulation tests + 7 Step-3 DB tests + 7 Step-2 synthetic data tests.
- **Live Uvicorn HTTP Verification (`127.0.0.1:8000`):**
  - `/docs`: `200`, `/redoc`: `200`
  - `/api/v1/health`: `"healthy"`
  - `/api/v1/ready`: `"ready"`, `seeded_facilities: 14`
  - `/api/v1/facilities`: `total: 14`
  - `POST /api/v1/requests`: `status: "active"`, `reasoning_mode: "deterministic_fallback"`
  - `PATCH /api/v1/simulation/facilities/{id}`: `reassessment_triggered: true`
  - `POST /api/v1/simulation/reset`: `facilities_restored: 14`, `totals` verified as `icu_beds_available=62/141`, `general_beds_available=356/620`, `oxygen_units_available=196/383` (matching Step 2 & Step 3).

---

## 4. Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `Address already in use` on port `8000` | Another process is listening on `8000` | Find PID with `Get-NetTCPConnection -LocalPort 8000` or use `--port 8001` |
| `422 Unprocessable Content` on `POST /requests` | Sum of requested resources is `0` or only one of `origin_lat`/`origin_lng` supplied | Supply `>= 1` requested bed/oxygen unit and omit both or supply both coordinates |
| `422` on `PATCH /simulation/facilities/{id}` | `available > total` or `depleted` status with `> 0` resources | Keep `0 <= available <= total` and zero out resources when marking `depleted` |

---

## 5. Screenshot Checklist

1. Uvicorn startup log showing `127.0.0.1:8000` and PostgreSQL connectivity verified.
2. Browser screenshot of `http://127.0.0.1:8000/docs` showing all `/api/v1` endpoints.
3. Terminal output of `Invoke-RestMethod` checks (`health`, `ready`, `dashboard/summary`, `POST /requests`, `PATCH`, `reset`).
4. Terminal output of `pytest backend\tests\ -v` showing `20 passed`.

## 6. Suggested Git Commit Commands

```powershell
git status
git add backend/app/ backend/tests/test_api_step4.py docs/
git commit -m "feat: implement Step 4 FastAPI backend, matching service, simulation engine, and isolated API tests"
```
