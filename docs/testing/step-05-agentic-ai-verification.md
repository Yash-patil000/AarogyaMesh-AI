# Step 5 Verification Guide — Gemini & LangGraph Agentic AI

## 1. Automated Test Suite (Mocked Gemini + Isolated PostgreSQL Schema)

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\ -v
```

**Observed Output:** `26 passed in 4.48s` (`6` Step 5 agent/reassessment/guardrail tests + `20` Step 2/3/4 regression tests).

---

## 2. Live Gemini + LangGraph + Autonomous Reassessment Demonstration

Start Uvicorn on `127.0.0.1:8000`:
```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Execute in a second PowerShell window:
```powershell
# 1. Reset baseline first
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/simulation/reset"

# 2. Submit natural-language simulated request (Gemini + LangGraph)
$req = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/requests" `
  -ContentType "application/json" `
  -Body '{"raw_query":"Find a facility near CIDCO with at least two ICU beds and three oxygen units within 10 km."}'
$req | ConvertTo-Json -Depth 5

# 3. Deplete the recommended facility's ICU capacity -> triggers autonomous reassessment
$mut = Invoke-RestMethod -Method Patch -Uri "http://127.0.0.1:8000/api/v1/simulation/facilities/$($req.recommended_facility_id)" `
  -ContentType "application/json" `
  -Body '{"icu_beds_available":0,"reason":"Live Step 5 demonstration: ICU beds depleted"}'
$mut

# 4. Inspect updated request, reassessment history, execution logs (run_sequence=2), and activity logs
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/requests/$($req.id)" | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/logs?limit=5" | ConvertTo-Json -Depth 4

# 5. Reset simulation resources back to baseline
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/simulation/reset"
```

### Actual Observed Live Verification Highlights
- **Initial Request:** `reasoning_mode = "gemini_langgraph"`, `extracted_origin = "CIDCO"`, `req_icu_beds = 2`, `req_oxygen_units = 3`, `interpret_request` invoked `resolve_supported_locality` tool, selected `CSN-SIM-001 - Sahyadri Horizon Care Hub (Fictional)` (`0.492 km`) with 3 ranked alternatives (`CSN-SIM-014`, `CSN-SIM-002`, `CSN-SIM-011`).
- **Autonomous Reassessment:** After `PATCH` set `CSN-SIM-001` ICU to `0`, `reassessment_triggered = true`, request switched to `CSN-SIM-011 - Osmanpura Apex Care (Fictional)` (`status = "reassessed"`, `reassessment_count = 1`, `run_sequence = 2` execution steps recorded). (During rapid multi-request reassessment, a transient provider `GoogleAPIError` triggered an explicitly labeled `deterministic_fallback` without disrupting reassessment.)
- **Reset:** `facilities_restored = 14`, baseline totals restored to `62/141` ICU, `356/620` general, `196/383` oxygen.

---

## 3. Troubleshooting

| Issue | Cause | Resolution |
|---|---|---|
| `404 NOT_FOUND` on `gemini-2.5-flash` | Google retired `gemini-2.5-flash` for new keys | Set `GEMINI_MODEL=gemini-3.5-flash-lite` in `backend/.env` |
| `reasoning_mode` returns `deterministic_fallback` | Missing key, rate limit (`429`), or transient `GoogleAPIError` | Check `fallback_reason`; verify `GEMINI_API_KEY` and free-tier RPM quota |
| `422` on ambiguous prompt | Prompt lacked bed/oxygen counts or locality | Include at least one resource quantity and a Chhatrapati Sambhajinagar locality |

---

## 4. Screenshot Checklist
1. `pytest backend\tests\ -v` output showing `26 passed`.
2. PowerShell JSON output of `POST /api/v1/requests` showing `reasoning_mode: "gemini_langgraph"`, `resolve_supported_locality` tool execution, and grounded summary.
3. PowerShell JSON output of `PATCH` + `GET /api/v1/requests/{id}` showing `status: "reassessed"`, `new_facility: CSN-SIM-011`, and `run_sequence: 2`.
4. PowerShell output of `POST /api/v1/simulation/reset` showing restored baseline counts.

## 5. Suggested Git Commit Commands

```powershell
git status
git add backend/app/ backend/scripts/init_db.py backend/tests/ backend/.env.example docs/
git commit -m "feat: implement Step 5 LangGraph + Google Gemini agentic AI with fallback and autonomous reassessment"
```
