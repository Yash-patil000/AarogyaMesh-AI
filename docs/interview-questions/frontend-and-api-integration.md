# Frontend & API Integration Interview Questions

## 1. Why did you disable automatic retries on `POST` and `PATCH` requests in `api/client.ts`?
`POST /requests` and `PATCH /simulation/facilities/{id}` mutate PostgreSQL state and trigger LangGraph/Gemini calls. Retrying non-idempotent mutations automatically after a slow timeout can create duplicate simulated requests or double-trigger reassessments, whereas `GET` reads are idempotent and safe to retry once.

## 2. How do you ensure Leaflet markers and search radii never mislead users about road navigation?
Every map popup and header states that distances are straight-line Haversine estimates (`not road navigation routes`), and the geodesic `Polyline` renders as a dashed straight line rather than a turn-by-turn road path.

## 3. Why install `react-is@19.0.0` alongside `recharts` and replace `framer-motion` with `motion`?
React 19 enforces stricter peer dependencies. Installing `react-is@19.0.0` ensures Recharts internal element checks render charts reliably, and `motion` (`motion/react`) provides native React 19 compatibility without peer dependency conflicts.

## 4. How does the frontend support accessibility and reduced-motion preferences?
`App.tsx` wraps routes in `<MotionConfig reducedMotion="user">`, `index.css` disables CSS pulse/dash animations inside `@media (prefers-reduced-motion: reduce)`, and controls include ARIA labels, `role="alert"` / `role="alertdialog"`, and keyboard-focusable navigation.

## 5. How does Expo Demonstration Mode avoid brittle hardcoded demo data?
Each stage of `ExpoDemoWizard` invokes live backend endpoints (`reset`, `createRequest`, `updateFacilityResources(activeDemoReq.recommended_facility_id)`, `getRequest`) and reads the actual returned `recommended_facility_id` and `reasoning_mode` dynamically.
