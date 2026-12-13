# Agentic AI Implementation Reference

## 1. Module Inventory (`backend/app/services/agent/`)

- [state.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/agent/state.py): `ExtractedRequirements`, `GroundedExplanation`, and `AgentState` TypedDict.
- [tools.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/agent/tools.py): `serialize_facility_snapshot` and `build_agent_toolkit` (7 read-only `@tool` closures bound per snapshot).
- [gemini_client.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/agent/gemini_client.py): `GeminiAgentClient` using `ChatGoogleGenerativeAI` (`gemini-3.5-flash-lite`), `bind_tools`, `with_structured_output`, `ThreadPoolExecutor` timeout wrapper, `max_retries=1`, and `sanitize_provider_error`.
- [fallback.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/agent/fallback.py): `detect_prompt_injection`, `parse_natural_language_deterministic`, and `build_deterministic_explanation`.
- [graph.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/agent/graph.py): `LangGraphResourceAgent` compiling the bounded 10-node `StateGraph`.

## 2. Database Integration (`v1.1.0`)
- [backend/app/models/entities.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/models/entities.py) and [backend/scripts/init_db.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/scripts/init_db.py) widen `reasoning_mode` `CHECK` constraints to `('gemini_langgraph', 'gemini', 'deterministic_fallback')` under schema version `v1.1.0`.
- [backend/app/services/request_service.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/request_service.py) runs `LangGraphResourceAgent.evaluate()` outside open DB transactions and applies `_prevent_stale_decision()` before committing.
