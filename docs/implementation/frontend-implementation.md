# Frontend Implementation Reference

## 1. Directory Structure (`frontend/src/`)

- `api/client.ts` — Typed REST client wrapping all 12 FastAPI `/api/v1` endpoints.
- `types/api.ts` — TypeScript contracts matching FastAPI Pydantic v2 schemas.
- `hooks/useDashboardData.ts` & `hooks/useTheme.ts` — Centralized polling, filters, and theme persistence.
- `components/` — `AppShell.tsx`, `SimulationBanner.tsx`, `BrandLogo.tsx`, `AnimatedCounter.tsx`, `StatusBadges.tsx`, `ResourceCharts.tsx`, `FacilityMap.tsx`, `AgentTimeline.tsx`, `ReassessmentBanner.tsx`, `FacilityListSection.tsx`, `AiAssistantPanel.tsx`, `SimulationControlPanel.tsx`, `ExpoDemoWizard.tsx`.
- `pages/` — `LandingPage.tsx`, `DashboardPage.tsx`, `AssistantPage.tsx`, `SimulationPage.tsx`, `LogsPage.tsx`, `AboutPage.tsx`.
- `test/App.test.tsx` & `test/setup.ts` — Vitest + React Testing Library automated suite.
