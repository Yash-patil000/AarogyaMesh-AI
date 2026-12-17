# Step 6 Verification Guide — React + Leaflet Frontend

## 1. Windows PowerShell Commands to Start Backend & Frontend

### Terminal 1 — FastAPI Backend (`127.0.0.1:8000`)
```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### Terminal 2 — React + Vite Frontend (`127.0.0.1:5173`)
```powershell
$env:PATH = "C:\Program Files\nodejs;" + $env:PATH
Set-Location frontend
npm run dev
```

---

## 2. Verification Commands & Observed Results

```powershell
# Frontend static typecheck, Vitest suite, and Vite production build
$env:PATH = "C:\Program Files\nodejs;" + $env:PATH
Set-Location frontend
npm run typecheck
npm test
npm run build

# Backend regression suite (from workspace root)
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\ -v
```

- `npm run typecheck` (`tsc --noEmit`): Passed (`0` errors).
- `npm test` (`vitest run`): `5 passed (5)` in `4.49s` (mocked API/Leaflet/Recharts in `jsdom`).
- `npm run build` (`tsc -b && vite build`): Passed (`3337 modules transformed`, built in `941ms`).
- `pytest backend\tests\ -v`: `26 passed in 4.45s`.
- Live HTTP + CORS check (`127.0.0.1:5173` <-> `127.0.0.1:8000`): Vite returned HTTP `200`, CORS preflight returned HTTP `200` (`Access-Control-Allow-Origin: http://127.0.0.1:5173`), `/api/v1/health` returned `"healthy"`.
- **Browser Automation Limitation:** `chrome_devtools` MCP was not connected in this environment, so interactive browser visual inspection (`http://127.0.0.1:5173/`) should be run manually in Chrome before Step 7 sign-off.

---

## 3. Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| Blank Recharts area | Missing `react-is` matching React 19 | Ensure `react-is@19.0.0` is installed in `frontend/package.json` |
| Map tiles not rendering | Offline network or blocked `tile.openstreetmap.org` | `FacilityMap` displays offline notice while preserving markers and facility cards |
| `Backend Offline` banner in UI | FastAPI server not running or wrong `VITE_API_BASE_URL` | Start Uvicorn on `127.0.0.1:8000` and check `frontend/.env` |

---

## 4. Screenshot Checklist (GDG DevFest Submission)
1. Landing page (`/`) in light and dark mode showing hero, animated mesh SVG, and disclaimer.
2. Dashboard (`/dashboard`) showing KPIs, Leaflet map with status markers, Recharts, and facility cards.
3. AI Assistant (`/assistant`) showing CIDCO NL request, `Gemini + LangGraph` badge, ranked alternatives, and `AgentTimeline` Run #1.
4. Autonomous Reassessment view showing depletion alert, previous -> new facility switch, and Run #2 trace.
5. Simulation Control Center (`/simulation`) & Activity Logs (`/logs`) showing confirmation dialog and audited events.

## 5. Suggested Git Commit Commands
```powershell
git status
git add frontend/ docs/
git commit -m "feat: implement Step 6 React + Vite + Tailwind + Leaflet frontend for AarogyaMesh AI"
```
