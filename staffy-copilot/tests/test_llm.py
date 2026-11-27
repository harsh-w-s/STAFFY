"""Parsing of streamed chunks into text / tool-call / usage events."""

from types import SimpleNamespace as NS

from staffy_copilot.llm import TextDelta, ToolCalls, Usage, _parse_stream


def tool_delta(index, id=None, name=None, args=None, extra=None):
    return NS(
        index=index,
        id=id,
        function=NS(name=name, arguments=args),
        model_extra=extra or {},
    )


def chunk(content=None, tool_calls=None, usage=None):
    choices = (
        []
        if content is None and tool_calls is None
        else [NS(delta=NS(content=content, tool_calls=tool_calls))]
    )
    return NS(choices=choices, usage=usage)


async def collect(chunks):
    async def stream():
        for c in chunks:
            yield c

    return [e async for e in _parse_stream(stream())]


async def test_openai_style_call_split_across_chunks():
    events = await collect(
        [
            chunk(tool_calls=[tool_delta(0, id="a", name="get_task", args='{"task')]),
            chunk(tool_calls=[tool_delta(0, args='_id": 4}')]),
            chunk(usage=NS(prompt_tokens=12, completion_tokens=3)),
        ]
    )
    [calls, usage] = events
    assert [(c.id, c.name, c.arguments) for c in calls.calls] == [
        ("a", "get_task", '{"task_id": 4}')
    ]
    assert usage == Usage(12, 3)


async def test_gemini_parallel_calls_share_index_zero():
    sig = {"extra_content": {"google": {"thought_signature": "abc"}}}
    events = await collect(
        [
            chunk(
                tool_calls=[
                    tool_delta(0, id="c1", name="team_workload", args="{}", extra=sig),
                    tool_delta(0, id="c2", name="stale_tasks", args='{"days":7}'),
                ]
            )
        ]
    )
    [calls] = [e for e in events if isinstance(e, ToolCalls)]
    assert [(c.id, c.name, c.arguments) for c in calls.calls] == [
        ("c1", "team_workload", "{}"),
        ("c2", "stale_tasks", '{"days":7}'),
    ]
    # The thought signature is kept so it can be sent back on the next request.
    assert calls.calls[0].to_message()["extra_content"] == sig["extra_content"]


async def test_text_streams_through():
    events = await collect([chunk(content="Hel"), chunk(content="lo")])
    assert events == [TextDelta("Hel"), TextDelta("lo")]
