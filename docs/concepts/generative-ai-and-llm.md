# Generative AI and Large Language Models (LLMs)

## 1. What Is Generative AI?
Generative AI refers to deep-learning models (particularly Transformer-based Large Language Models) trained on massive corpora to interpret unstructured human language and generate structured or natural-language outputs.

## 2. Why Use an LLM in AarogyaMesh AI?
Healthcare resource coordination requests arrive as informal text (*"Find a facility near CIDCO with at least two ICU beds and three oxygen units within 10 km"*). An LLM handles varied phrasing, word-numbers, and locality references while generating human-readable operational summaries.

## 3. How It Works Safely Here
Rather than letting an LLM guess hospital capacity from memory (which causes hallucinations), AarogyaMesh AI pairs **structured Pydantic outputs** (`ExtractedRequirements`, `GroundedExplanation`) with **deterministic database lookups and mathematical ranking**.

## 4. Real-World Use Cases
- Natural-language triage intake normalization (extracting structured fields from dispatcher notes).
- Grounded operational summary generation over verified ERP/inventory query results.
- Automated incident summarization across observability platforms.
