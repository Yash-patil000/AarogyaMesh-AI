# LangGraph StateGraph Concepts

## 1. What Is LangGraph?
LangGraph is a Python orchestration framework built on `langchain-core` for constructing **stateful, graph-based agent workflows** with typed state (`TypedDict`), explicit nodes, conditional routing edges, and bounded recursion limits.

## 2. Why Use LangGraph Instead of an Unbounded Agent Loop?
- **Deterministic Control Flow:** Critical invariants (eligibility filtering, capacity checks, grounding validation) execute in guaranteed graph nodes that the LLM cannot skip.
- **Bounded Execution:** Explicit `step_count < max_steps` and `recursion_limit=20` prevent runaway token loops and infinite retries.
- **Full Auditability:** Every node records sanitized input, output, tool name, reasoning mode, and duration into `agent_execution_logs`.

## 3. How It Works in AarogyaMesh AI
`LangGraphResourceAgent` ([backend/app/services/agent/graph.py](file:///D:/Devops-Project/AarogyaMesh-AI/backend/app/services/agent/graph.py)) defines a 10-node `StateGraph(AgentState)` with conditional edges after `validate_requirements`, `evaluate_eligibility`, and `generate_explanation`, ensuring every path converges through `validate_result` and `record_trace` before `END`.

## 4. Real-World Use Cases
- Regulated enterprise triage workflows requiring auditable decision graphs.
- Multi-step retrieval, policy verification, and human-in-the-loop approval pipelines.
- Automated failover orchestration with deterministic safety gates.
