# Frontend Architecture — AarogyaMesh AI

## 1. Overview

The AarogyaMesh AI frontend is a **React 19 + TypeScript + Vite** single-page application styled with **Tailwind CSS v4** and powered by **Leaflet / OpenStreetMap** and **Recharts**. It provides a multi-page GDG DevFest exhibition interface over the FastAPI `/api/v1` backend.

---

## 2. Routing & Application Architecture

```mermaid
flowchart TD
    INDEX["index.html + main.tsx<br/>(Leaflet CSS + Tailwind v4)"] --> APP["App.tsx<br/>(BrowserRouter + MotionConfig reducedMotion='user')"]
    APP --> HOOK["useDashboardData + useTheme"]
    HOOK --> CLIENT["Typed API Client (api/client.ts)<br/>(Timeouts, AbortController, GET-only retries)"]
    CLIENT -->|HTTP JSON| API["FastAPI Backend (127.0.0.1:8000/api/v1)"]
    APP --> SHELL["AppShell (SimulationBanner, Collapsible Sidebar, Polling Header)"]
    SHELL --> P1["/ (LandingPage)"]
    SHELL --> P2["/dashboard (DashboardPage)"]
    SHELL --> P3["/assistant (AssistantPage)"]
    SHELL --> P4["/simulation (SimulationPage)"]
    SHELL --> P5["/logs (LogsPage)"]
    SHELL --> P6["/about (AboutPage)"]
```

---

## 3. Design Principles

- **Zero Hardcoded Secrets:** Only non-secret `VITE_API_BASE_URL` and `VITE_SIMULATION_BANNER` exist in `frontend/.env`. All Gemini calls stay strictly server-side.
- **Lazy Code Splitting:** Route pages are lazy-loaded via `React.lazy` and `Suspense` skeletons.
- **Accessibility:** Light/dark mode toggle, keyboard-navigable controls, ARIA alerts/dialogs, and `<MotionConfig reducedMotion="user">` respecting OS reduced-motion settings.
