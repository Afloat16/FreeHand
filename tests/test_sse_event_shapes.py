"""Malformed streamed JSON must enter the normal interrupted-stream recovery path."""
import io
import json
from types import SimpleNamespace

import pytest

from fake_providers import _Server
from fakes import load_runtime, make_session, meta, send_sse, stream_events, transcript
from freehand.runtime import providers
from test_transport import finish_response


@pytest.mark.parametrize("value", [None, True, 1, "diagnostic", []])
@pytest.mark.parametrize("provider", ["responses", "chat"])
def test_non_object_sse_events_raise_a_recoverable_stream_error(value, provider):
    wire = io.BytesIO(f"data: {json.dumps(value)}\n\n".encode())
    with pytest.raises(providers.StreamInterrupted, match="event object"):
        if provider == "responses":
            providers.read_stream(wire)
        else:
            providers.Chat().read_stream(wire, SimpleNamespace(_on_stream=lambda *_: None))


def test_a_malformed_responses_event_is_retried_without_losing_the_prompt(tmp_path):
    def answer(handler, number, body):
        if number == 0:
            handler.send_response(200)
            handler.send_header("Content-Type", "text/event-stream")
            handler.end_headers()
            handler.wfile.write(b"data: null\n\n")
        else:
            send_sse(handler, stream_events(finish_response()))

    server = _Server(answer)
    try:
        directory = make_session(tmp_path, server.url)
        runtime = load_runtime(directory)
        runtime.RETRY_DELAY_S = .01
        assert runtime.Agent(directory).run() == 0
    finally:
        server.close()
    assert len(server.requests) == 2
    assert server.requests[0]["input"] == server.requests[1]["input"]
    assert meta(directory)["status"] == "done"
    assert any(item.get("role") == "assistant" for item in transcript(directory))
