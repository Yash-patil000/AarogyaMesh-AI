# Google Gemini API Concepts

## 1. What Is the Google Gemini API?
The Google Gemini API provides programmatic access to Google's Gemini family of multimodal and reasoning models (such as `gemini-3.5-flash-lite`) via the `google-genai` SDK and `langchain-google-genai`.

## 2. Why Use Gemini in AarogyaMesh AI?
- Fast, low-latency inference (`gemini-3.5-flash-lite`) ideal for interactive dashboard workflows.
- Native **JSON Schema structured output** (`with_structured_output`) and **function/tool calling** (`bind_tools`).

## 3. How It Works in This Project
1. `GEMINI_API_KEY` and `GEMINI_MODEL` are loaded solely from `backend/.env` via `Settings`.
2. `GeminiAgentClient` invokes `ChatGoogleGenerativeAI` inside a bounded `ThreadPoolExecutor` timeout (`GEMINI_TIMEOUT_SECONDS = 12.0`) with `max_retries = 1`.
3. Errors (401/403 auth, 404 retired model, 429 quota/rate limit, timeouts, network errors) are sanitized to redact keys and routed to `deterministic_fallback`.

## 4. Limitations & Quota Dependencies
Free-tier Gemini API keys have per-minute and daily rate limits, and older model IDs (such as `gemini-2.5-flash` for new keys) can be deprecated by the provider. Always verify available models via `client.models.list()` and maintain an explicit deterministic fallback.
