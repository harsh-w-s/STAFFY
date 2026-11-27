# ADR-0004: LLM through an OpenAI-compatible API, Gemini free tier by default

- **Status:** Accepted
- **Date:** 2026-11-27

## Context
The copilot needs an LLM that streams and calls tools. The project has no budget: the Anthropic and OpenAI APIs both need prepaid credit (a Claude Pro subscription does not include API access). The public demo also needs a hard spending cap.

## Options considered
1. **Anthropic or OpenAI with paid credit.** Strong tool calling, but needs money. Rejected for now.
2. **Google Gemini free tier.** No card needed. Tool calling is good. Rate limits per minute and per day, and on the free tier Google may use prompts to improve its products (acceptable for demo data). Bigger Flash models were often "high demand" (503) on the free tier when tested, while `gemini-3.5-flash-lite` answered tool calls in about 1–2 s.
3. **Groq free tier.** No card needed, open models; tool calling a bit less reliable.

## Decision
Use Gemini's free tier through its **OpenAI-compatible** endpoint, with the `openai` Python SDK. The provider is chosen only by configuration: `LLM_BASE_URL`, `LLM_MODEL`, `LLM_FALLBACK_MODELS` and `LLM_API_KEY`. The default model is `gemini-3.5-flash-lite`. If a model returns 429 or 503, the client tries the next model in the fallback list.

## Consequences
- **Spending cap of $0:** the free quota is the cap. When it is used up, users see "try again later" instead of creating a bill. A per-user hourly message limit stops one visitor from using up the daily quota.
- **Switching provider** (to Groq, OpenAI, or Anthropic's OpenAI-compatible endpoint) needs only new environment variables.
- **Provider quirks** must be handled in `llm.py`:
  - Gemini returns a `thought_signature` field on tool calls, which must be sent back unchanged.
  - Gemini streams parallel tool calls that all use index 0, so a new call id starts a new call.
- **Answer quality** is limited by a "lite" model. The system prompt and tool results are kept short and structured to make up for it.
