"""Cancellation and request timeouts cover an MCP worker that stops reading stdin."""
from __future__ import annotations

import contextlib
import os
import signal
import sys
import threading
import time

import pytest

from freehand.acp_mcp import Slot
from test_mcp import STDIO_SERVER


@pytest.mark.parametrize("action", ["cancel", "timeout"])
def test_large_request_cannot_hold_a_stalled_worker_open(action):
    slot = Slot("stalled", {"command": sys.executable, "args": ["-c", "import time; time.sleep(60)"]})
    finished, cancelled = threading.Event(), threading.Event()
    errors = []

    def request():
        try:
            slot.request({"method": "call", "tool": "echo", "arguments": {"text": "x" * 1_000_000},
                          "timeout": .25 if action == "timeout" else 5}, lambda: True)
        except Exception as exc:
            errors.append(exc)
        finally:
            finished.set()

    def cancel():
        slot.stop()
        cancelled.set()

    thread = threading.Thread(target=request, daemon=True)
    thread.start()
    deadline = time.monotonic() + 3
    while slot.proc is None and time.monotonic() < deadline:
        time.sleep(.01)
    proc = slot.proc
    assert proc is not None
    stopper = None
    try:
        if action == "cancel":
            time.sleep(.05)
            stopper = threading.Thread(target=cancel, daemon=True)
            stopper.start()
            assert cancelled.wait(1), "cancel blocked behind a write to the worker's full stdin pipe"
        assert finished.wait(1), "the request timeout did not cover writing to the worker"
        assert errors
        assert proc.poll() is not None
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        thread.join(3)
        if stopper:
            stopper.join(3)
        slot.stop()


def test_large_request_and_reused_worker_still_deliver_complete_messages():
    slot = Slot("echo", {"command": sys.executable, "args": ["-u", "-c", STDIO_SERVER]})
    try:
        for text in ("x" * 200_000, "next request"):
            result = slot.request({"method": "call", "tool": "echo", "arguments": {"text": text}, "timeout": 3},
                                  lambda: True)
            assert result["content"][0]["text"].startswith(text + " | roots: -32601")
    finally:
        slot.stop()
