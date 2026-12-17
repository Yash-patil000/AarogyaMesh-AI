# Frontend State Management Concepts

## 1. What Is Frontend State Management?
Frontend state management coordinates server-fetched telemetry (facilities, requests, logs), UI state (active filters, theme, collapsible sidebar, confirmation dialogs), and derived views (selected map marker, active reassessment alert).

## 2. Why Use a Custom Hook (`useDashboardData`) Here?
Instead of adding heavy global state boilerplate for a 6-page application, `useDashboardData` ([frontend/src/hooks/useDashboardData.ts](file:///D:/Devops-Project/AarogyaMesh-AI/frontend/src/hooks/useDashboardData.ts)) centralizes API loading, polling intervals, connection status, and mutation-triggered refreshes in one composable React hook shared across Dashboard, Assistant, and Simulation pages.

## 3. How It Works
- `useTheme` synchronizes `"light" | "dark"` mode with `localStorage` and `<html>.classList`.
- `useDashboardData` runs parallel `Promise.all` fetches on mount and after any mutation (`POST /requests`, `PATCH /simulation/facilities/{id}`, `POST /simulation/reset`), avoiding stale UI state.

## 4. Real-World Use Cases
- Real-time operations consoles synchronizing maps, KPIs, and audit tables.
- Multi-view SaaS dashboards sharing authenticated workspace snapshots.
