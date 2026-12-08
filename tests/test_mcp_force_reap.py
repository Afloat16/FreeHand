"""Closing an unresponsive stdio server must reap the process it forcibly stops."""
import sys

from freehand import mcp


def test_forced_stdio_shutdown_reaps_the_server_before_returning():
    transport = mcp.Stdio({"command": sys.executable, "args": ["-c",
                           "import sys, time; sys.stdin.read(); time.sleep(60)"]})
    try:
        transport.close()
        assert transport.proc.returncode is not None, "The forced-stop child was left unreaped"
        assert transport.proc.returncode != 0
    finally:
        if transport.proc.poll() is None:
            transport.proc.kill()
        transport.proc.wait()
