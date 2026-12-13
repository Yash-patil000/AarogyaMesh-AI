# Agentic AI & LangGraph Interview Questions

## 1. How do you prevent Gemini from hallucinating hospital IDs, bed counts, or distances?
All facility queries, Haversine calculations, eligibility checks, and composite scoring run deterministically inside read-only LangChain `@tool` functions over PostgreSQL snapshots. Gemini only receives validated candidate JSON and `validate_result` verifies that the explanation cites actual ranked facility codes without clinical claims.

## 2. Why does AarogyaMesh AI commit simulation mutations before calling Gemini for reassessment?
Holding a PostgreSQL transaction open during a 1–12 second external HTTP call locks rows and starves connection pools. Committing first releases locks, lets the agent read the updated state cleanly, and `_prevent_stale_decision()` revalidates fresh DB capacity right before writing the new recommendation.

## 3. How does your agent handle prompt injection inside `raw_query`?
`raw_query` is wrapped in `<untrusted_user_request>` delimiters with explicit system instructions, scanned by `detect_prompt_injection()`, and never granted write tools or authority to bypass `evaluate_facility_eligibility`.

## 4. What happens when Gemini hits a timeout, retired model error, or quota exhaustion?
`GeminiAgentClient` enforces a `ThreadPoolExecutor` timeout (`GEMINI_TIMEOUT_SECONDS`), sanitizes provider errors to strip API keys (`sanitize_provider_error`), and routes to `handle_fallback`, which uses deterministic NL parsing/ranking and explicitly marks `reasoning_mode = "deterministic_fallback"` plus `fallback_reason`.

## 5. Why use a bounded `StateGraph` instead of an open-ended ReAct loop?
A bounded `StateGraph` guarantees deterministic hard constraints always execute in order, enforces `step_count <= max_steps` and `recursion_limit=20`, reduces unnecessary LLM calls (skipping NL parsing during reassessment), and writes clean step-by-step audit rows to `agent_execution_logs`.
