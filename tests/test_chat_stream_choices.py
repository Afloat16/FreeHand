"""Streaming must select the same answer as a non-streamed Chat Completions reply."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from freehand.runtime.providers import Chat, StreamInterrupted


def stream(chunks):
    return iter(line for chunk in chunks for line in [f"data: {json.dumps(chunk)}\n".encode(), b"\n"])


def test_interleaved_choices_do_not_mix_text_reasoning_or_finish_reason():
    events = []
    agent = SimpleNamespace(_on_stream=lambda kind, data: events.append((kind, data)))
    reply = Chat().read_stream(stream([
        {"choices": [{"index": 1, "delta": {"content": "wrong", "reasoning_content": "other"}},
                     {"index": 0, "delta": {"content": "chosen", "reasoning_content": "primary"}}]},
        {"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"},
                     {"index": 1, "delta": {}, "finish_reason": "length"}]},
    ]), agent)

    assert reply["output"] == {"role": "assistant", "content": "chosen", "reasoning_content": "primary"}
    assert reply["status"] == "completed"
    assert [d["delta"] for kind, d in events if kind == "response.output_text.delta"] == ["chosen"]
    assert [d["delta"] for kind, d in events if kind == "response.reasoning_summary_text.delta"] == ["primary"]


def test_tool_indices_from_other_choices_do_not_overwrite_the_selected_tool():
    chosen = {"index": 0, "id": "chosen", "type": "function",
              "function": {"name": "bash", "arguments": '{"command":"pwd"}'}}
    other = {"index": 0, "id": "other", "type": "function",
             "function": {"name": "different", "arguments": '{"command":"false"}'}}
    reply = Chat().read_stream(stream([
        {"choices": [{"index": 0, "delta": {"tool_calls": [chosen]}, "finish_reason": "tool_calls"},
                     {"index": 1, "delta": {"tool_calls": [other]}, "finish_reason": "tool_calls"}]},
    ]), SimpleNamespace(_on_stream=lambda *args: None))

    assert reply["output"]["tool_calls"] == [{k: v for k, v in chosen.items() if k != "index"}]


def test_another_choices_finish_does_not_complete_a_truncated_primary_reply():
    with pytest.raises(StreamInterrupted):
        Chat().read_stream(stream([
            {"choices": [{"index": 0, "delta": {"content": "unfinished"}},
                         {"index": 1, "delta": {}, "finish_reason": "stop"}]},
        ]), SimpleNamespace(_on_stream=lambda *args: None))


def test_gateways_omitting_the_single_choice_index_still_work():
    reply = Chat().read_stream(stream([
        {"choices": [{"delta": {"content": "single"}, "finish_reason": "stop"}]},
    ]), SimpleNamespace(_on_stream=lambda *args: None))
    assert reply["output"]["content"] == "single" and reply["status"] == "completed"
