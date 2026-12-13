# LangGraph Bounded StateGraph Workflow

## 1. Workflow Diagram

```mermaid
flowchart TD
    START((START)) --> INTERPRET["1. interpret_request"]
    INTERPRET --> VALIDATE["2. validate_requirements"]
    VALIDATE -->|Validation Errors or Budget Exhausted| FALLBACK["8. handle_fallback"]
    VALIDATE -->|Valid Requirements| DISCOVER["3. discover_facilities"]
    DISCOVER --> DIST["4. calculate_distances"]
    DIST --> ELIG["5. evaluate_eligibility"]
    ELIG -->|0 Eligible Candidates| EXPLAIN["7. generate_explanation (no-match)"]
    ELIG -->|>= 1 Eligible Candidates| RANK["6. rank_candidates"]
    RANK --> EXPLAIN
    EXPLAIN -->|Gemini Succeeded| CHECK["9. validate_result"]
    EXPLAIN -->|Gemini Unavailable / Error| FALLBACK
    FALLBACK --> CHECK
    CHECK --> TRACE["10. record_trace"]
    TRACE --> FINISH((END))
```

---

## 2. Node Summary (`backend/app/services/agent/graph.py`)

| Node | Responsibility | Tools / Models Used |
|---|---|---|
| `interpret_request` | Extracts locality, bed/oxygen counts, radius, injection flags; skips redundant LLM parse on reassessment | `ChatGoogleGenerativeAI.bind_tools` + `ExtractedRequirements` (or deterministic parser) |
| `validate_requirements` | Rejects missing quantities or unknown/missing localities without inventing defaults | Deterministic Python validator |
| `discover_facilities` | Loads fictional facility metadata & synthetic capacities from snapshot | `query_fictional_facilities`, `get_synthetic_resource_availability` |
| `calculate_distances` | Resolves locality coords & computes straight-line Haversine distances | `resolve_supported_locality`, `calculate_haversine_distance_km` |
| `evaluate_eligibility` | Filters out `depleted`, insufficient capacity, and out-of-radius facilities | `evaluate_facility_eligibility` |
| `rank_candidates` | Scores & ranks top recommendation + up to 3 alternatives | `rank_eligible_facilities`, `get_eligible_alternatives` |
| `generate_explanation` | Generates grounded non-clinical explanation strictly from validated JSON | `GroundedExplanation` via Gemini |
| `handle_fallback` | Builds deterministic explanation and sets `deterministic_fallback` + reason | `build_deterministic_explanation` |
| `validate_result` | Verifies selected code is in ranked list & rejects clinical claims/hallucinations | Guardrail validator |
| `record_trace` | Finalizes bounded execution trace (`AgentExecutionLog`) | Trace serializer |
