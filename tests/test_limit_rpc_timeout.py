"""The plan-limit deadline includes descendants that inherit the app server's pipes."""
from __future__ import annotations

import os
import sys
import time

import pytest

from freehand import limits


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups")
def test_rpc_timeout_stops_descendants_holding_stdout_open():
    script = (
        "import subprocess, sys, time\n"
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(3)'])\n"
        "time.sleep(30)\n"
    )
    started = time.monotonic()

    with pytest.raises(OSError, match="closed before it answered"):
        limits._rpc([sys.executable, "-c", script], [], timeout=0.2)

    assert time.monotonic() - started < 2


def test_rpc_closes_its_pipes_after_timeout(monkeypatch):
    original = limits.subprocess.Popen
    started = []

    def capture(*args, **kwargs):
        proc = original(*args, **kwargs)
        started.append(proc)
        return proc

    monkeypatch.setattr(limits.subprocess, "Popen", capture)
    with pytest.raises(OSError, match="closed before it answered"):
        limits._rpc([sys.executable, "-c", "import time; time.sleep(30)"], [], timeout=0.1)

    assert started[0].returncode is not None
    assert started[0].stdin.closed and started[0].stdout.closed
