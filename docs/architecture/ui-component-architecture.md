# UI Component Architecture

## 1. Component Hierarchy

```mermaid
flowchart TD
    SHELL["AppShell"] --> BANNER["SimulationBanner"]
    SHELL --> LOGO["BrandLogo"]
    DASH["DashboardPage"] --> KPI["AnimatedCounter KPI Cards"]
    DASH --> EXPO["ExpoDemoWizard (9-Stage Guided Demo)"]
    DASH --> REASSESS["ReassessmentBanner"]
    DASH --> MAP["FacilityMap (Leaflet + OSM)"]
    DASH --> TIMELINE["AgentTimeline (Grouped by run_sequence)"]
    DASH --> CHARTS["ResourceCharts (Recharts Bar + Donut)"]
    DASH --> LIST["FacilityListSection (Search + Status/Min Filters)"]
    ASSIST["AssistantPage"] --> PANEL["AiAssistantPanel"]
    SIM["SimulationPage"] --> SIMCTL["SimulationControlPanel"]
```

---

## 2. Visual & UX Semantics

- **Color Coding:** Deep Teal (`#0F766E`) primary brand; Emerald (`operational`), Amber (`strained`), Rose (`depleted`), Purple (`Gemini + LangGraph` / `Autonomous Reassessment`), Cyan (`Eligible Alternatives`).
- **Truthful Attribution:** `ReasoningModeBadge` renders distinct badges for `Gemini + LangGraph` vs. `Deterministic Fallback` with `fallback_reason` callout.
- **No Fabricated Telemetry:** All charts, timelines, and counters derive strictly from live FastAPI JSON responses.
