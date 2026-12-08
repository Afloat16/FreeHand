"""Stopping a model call must also interrupt a stalled HTTP error response body."""
from __future__ import annotations

import http.client
import threading

import pytest

from fake_providers import _Server
from fakes import make_session
from freehand.runtime.agent import Agent, Cancelled


@pytest.mark.parametrize("provider", ["openai-chat", "openai-responses"])
@pytest.mark.parametrize("status", [400, 429])
def test_stop_interrupts_a_stalled_http_error_body(tmp_path, monkeypatch, provider, status):
    reading = threading.Event()
    release = threading.Event()
    read = http.client.HTTPResponse.read

    def observe_read(response, *args, **kwargs):
        if response.status == status:
            reading.set()
        return read(response, *args, **kwargs)

    monkeypatch.setattr(http.client.HTTPResponse, "read", observe_read)

    def respond(handler, _index, _body):
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", "1000")
        handler.end_headers()
        handler.wfile.write(b'{"error":')
        handler.wfile.flush()
        release.wait(5)

    server = _Server(respond)
    agent = Agent(make_session(tmp_path, server.url + "/v1", provider=provider, stream_idle_timeout_ms=10_000))
    agent.start()
    errors = []

    def submit():
        try:
            agent.submit("hello")
        except BaseException as error:
            errors.append(error)

    worker = threading.Thread(target=submit, daemon=True)
    try:
        worker.start()
        assert reading.wait(3), "the call never began reading the error body"
        agent.cancel()
        worker.join(1)
        assert not worker.is_alive(), "Stop still waits for the stalled error body"
        assert len(errors) == 1 and isinstance(errors[0], Cancelled)
        assert len(server.requests) == 1
        assert agent._abort is None and agent._resp is None
    finally:
        release.set()
        worker.join(3)
        server.close()
