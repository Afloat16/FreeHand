"""Two open interfaces must share the same monotonically numbered call trace."""
from __future__ import annotations

from fakes import FakeResponses, say
from freehand import session
from freehand.runtime.agent import Agent
from freehand.runtime.calltrace import Reader, trace_dir


def test_trace_stays_lossless_when_two_open_agents_take_turns(tmp_path):
    server = FakeResponses([[say("first")], [say("second")], [say("third")]])
    try:
        directory = session.create(tmp_path, interactive=True, overrides={"api_base": server.url})
        first, second = Agent(directory), Agent(directory)
        for agent in (first, second):
            agent.log_to_stderr = False
            agent.start()
        assert first.submit("one")[0] == "replied"
        assert second.submit("two")[0] == "replied"
        assert first.submit("three")[0] == "replied"

        reader = Reader(trace_dir(directory))
        assert sorted(reader.requests) == [1, 2, 3]
        for n, sent in enumerate(server.requests, 1):
            assert reader.body(n) == sent
            assert reader.check(n)
    finally:
        server.close()


def test_headless_run_refreshes_a_trace_opened_before_another_turn(tmp_path):
    server = FakeResponses([[say("first")], [say("second")]])
    try:
        directory = session.create(tmp_path, interactive=True, overrides={"api_base": server.url})
        waiting, running = Agent(directory), Agent(directory)
        for agent in (waiting, running):
            agent.log_to_stderr = False
        running.start()
        assert running.submit("one")[0] == "replied"
        assert waiting.run() == 0

        reader = Reader(trace_dir(directory))
        assert sorted(reader.requests) == [1, 2]
        for n, sent in enumerate(server.requests, 1):
            assert reader.body(n) == sent and reader.check(n)
    finally:
        server.close()
