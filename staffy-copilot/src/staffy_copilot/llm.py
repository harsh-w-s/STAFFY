"""Streaming LLM client for any OpenAI-compatible chat API (default: Gemini free tier).

The rest of the app only sees the small event types below, so tests can swap in a fake
model and the provider can change through configuration alone (ADR-0004).
"""

import logging
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol

import openai
from openai import AsyncOpenAI

from staffy_copilot.config import Settings

log = logging.getLogger(__name__)


@dataclass
class TextDelta:
    text: str


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str  # JSON string, as produced by the model
    # Provider-specific fields (e.g. Gemini's thought signature) that must be sent back.
    extra: dict[str, Any] = field(default_factory=dict)

    def to_message(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": "function",
            "function": {"name": self.name, "arguments": self.arguments},
            **self.extra,
        }


@dataclass
class ToolCalls:
    calls: list[ToolCall]


@dataclass
class Usage:
    input_tokens: int
    output_tokens: int


LLMEvent = TextDelta | ToolCalls | Usage


class LLMUnavailableError(Exception):
    """The provider failed or every model is over quota."""


class LLM(Protocol):
    def stream(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> AsyncIterator[LLMEvent]: ...


class OpenAICompatibleLLM:
    def __init__(self, settings: Settings):
        self._client = AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key or "missing",
            timeout=settings.llm_timeout_seconds,
            max_retries=1,
        )
        self._models = settings.llm_models
        self._configured = bool(settings.llm_api_key)

    async def stream(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> AsyncIterator[LLMEvent]:
        if not self._configured:
            raise LLMUnavailableError("The copilot has no LLM API key configured.")

        last_error: Exception | None = None
        for model in self._models:
            try:
                stream = await self._client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=tools or openai.omit,
                    stream=True,
                    stream_options={"include_usage": True},
                )
            except (
                openai.RateLimitError,
                openai.InternalServerError,
                openai.APIConnectionError,
            ) as exc:
                # Overloaded or over quota: try the next model before giving up.
                log.warning("LLM model %s unavailable: %s", model, exc)
                last_error = exc
                continue
            except openai.APIError as exc:
                log.error("LLM request to %s failed: %s %s", model, exc, getattr(exc, "body", ""))
                raise LLMUnavailableError(f"LLM request failed: {exc}") from exc

            async for event in _parse_stream(stream):
                yield event
            return

        if isinstance(last_error, openai.RateLimitError):
            raise LLMUnavailableError(
                "The copilot has reached its free usage limit for now. Please try again later."
            )
        raise LLMUnavailableError("The AI model is busy right now. Please try again in a minute.")


async def _parse_stream(stream: Any) -> AsyncIterator[LLMEvent]:
    """Turn OpenAI-style chunks into text deltas, one ToolCalls event and a Usage event."""
    slots: list[dict[str, Any]] = []  # tool calls in arrival order
    current: dict[int, dict[str, Any]] = {}  # stream index -> slot being filled
    usage: Usage | None = None

    async for chunk in stream:
        if chunk.usage:
            usage = Usage(chunk.usage.prompt_tokens or 0, chunk.usage.completion_tokens or 0)
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        if delta.content:
            yield TextDelta(delta.content)
        for tc in delta.tool_calls or []:
            index = tc.index or 0
            slot = current.get(index)
            # OpenAI continues a call by index; Gemini sends parallel calls that all use
            # index 0 but carry different ids, so a new id always starts a new call.
            if slot is None or (tc.id and slot["id"] and tc.id != slot["id"]):
                slot = {"id": None, "name": "", "args": "", "extra": {}}
                slots.append(slot)
                current[index] = slot
            if tc.id:
                slot["id"] = tc.id
            if tc.function and tc.function.name:
                slot["name"] += tc.function.name
            if tc.function and tc.function.arguments:
                slot["args"] += tc.function.arguments
            if tc.model_extra:
                slot["extra"].update(tc.model_extra)

    if slots:
        yield ToolCalls(
            [
                ToolCall(
                    id=slot["id"] or f"call_{uuid.uuid4().hex[:12]}",
                    name=slot["name"],
                    arguments=slot["args"] or "{}",
                    extra=slot["extra"],
                )
                for slot in slots
            ]
        )
    if usage:
        yield usage
