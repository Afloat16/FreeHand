"""Forced MCP shutdown must collect the child's exit status before returning."""
import sys

from freehand import mcp


def test_forced_stdio_shutdown_reaps_the_child(monkeypatch):
    transport = mcp.Stdio({"command": sys.executable,
                           "args": ["-c", "import time; time.sleep(60)"]})
    original_wait = transport.proc.wait

    def short_wait(timeout=None):
        return original_wait(min(timeout, .05) if timeout is not None else None)

    monkeypatch.setattr(transport.proc, "wait", short_wait)
    try:
        transport.close()
        assert transport.proc.returncode is not None, "close() returned without reaping the killed server"
        assert transport.proc.returncode != 0
    finally:
        if transport.proc.poll() is None:
            transport.proc.kill()
        original_wait()
