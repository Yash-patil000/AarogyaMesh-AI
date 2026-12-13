# Agentic AI Architecture — AarogyaMesh AI

## 1. Purpose

The Step 5 Agentic AI layer transforms AarogyaMesh AI from a static structured matcher into a bounded, tool-using, explainable **LangGraph + Google Gemini** system capable of interpreting natural-language requests, calling controlled read-only tools, enforcing deterministic hard constraints, and autonomously reassessing recommendations when synthetic capacity changes.

---

## 2. Architecture Diagram

```mermaid
flowchart TD
    REQ["Simulated Request / Post-Commit Trigger"] --> SNAP["Short Read Tx: Load Committed Facility Snapshot"]
    SNAP --> CLOSE["Close DB Session (Zero Locks Held During AI Calls)"]
    CLOSE --> GRAPH["Bounded LangGraph StateGraph (max_steps <= 12)"]

    subgraph LangGraph["LangGraph + Controlled Tools"]
        N1["interpret_request<br/>(Gemini + resolve_supported_locality tool)"]
        N2["validate_requirements<br/>(Deterministic missing/ambiguous check)"]
        N3["discover_facilities & calculate_distances<br/>(Read-only @tool calls)"]
        N4["evaluate_eligibility & rank_candidates<br/>(Hard capacity + Haversine scoring)"]
        N5["generate_explanation<br/>(Gemini GroundedExplanation)"]
        N6["handle_fallback<br/>(Explicit deterministic_fallback)"]
        N7["validate_result & record_trace"]
    end

    GRAPH --> REVAL["Fresh DB Write Tx: Revalidate Against Latest Committed State"]
    REVAL --> PERSIST["Persist Request, ReassessmentHistory, AgentExecutionLog, ActivityLog"]
```

---

## 3. Core Design Guarantees

1. **Deterministic Eligibility Before AI Explanation:** The LLM never overrides capacity, depleted status, or search radius constraints.
2. **Zero Open DB Transactions During AI Calls:** Snapshots are read and closed before LangGraph runs; recommendations are revalidated against fresh PostgreSQL state before writing.
3. **Explicit Provenance:** Live Gemini + LangGraph runs store `reasoning_mode = 'gemini_langgraph'`; fallback runs store `reasoning_mode = 'deterministic_fallback'` plus `fallback_reason`.
4. **Strict Simulation Scope:** Fictional facilities, synthetic resources, straight-line Haversine distances, and zero clinical/admission advice.
