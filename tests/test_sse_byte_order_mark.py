"""An initial UTF-8 byte-order mark must not consume the first streamed event."""
import io
import json
from types import SimpleNamespace

from freehand.runtime import providers


def test_initial_bom_is_ignored_but_bom_in_data_is_preserved():
    stream = io.BytesIO(b"\xef\xbb\xbfdata: first\n\ndata: \xef\xbb\xbfsecond\n\n")
    assert list(providers.iter_sse(stream)) == [(None, "first"), (None, "\ufeffsecond")]


def test_chat_does_not_lose_the_first_text_chunk_after_a_bom():
    chunks = [{"choices": [{"delta": {"content": "Hello"}}]},
              {"choices": [{"delta": {"content": " world"}, "finish_reason": "stop"}]}]
    stream = b"\xef\xbb\xbf" + b"".join(f"data: {json.dumps(chunk)}\n\n".encode() for chunk in chunks)
    result = providers.Chat().read_stream(io.BytesIO(stream), SimpleNamespace(_on_stream=lambda *_: None))
    assert result["output"]["content"] == "Hello world"


def test_responses_event_name_after_a_bom_is_not_dropped():
    response = {"response": {"status": "completed", "output": [], "usage": {}}}
    stream = io.BytesIO(b"\xef\xbb\xbfevent: response.completed\n" + f"data: {json.dumps(response)}\n\n".encode())
    assert providers.read_stream(stream) == response["response"]
