"""Stopping a user command also stops descendants after the group leader exits."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time

import pytest

from freehand.inputs import stop_shell


@pytest.mark.skipif(not hasattr(os, "killpg"), reason="POSIX process groups")
@pytest.mark.parametrize("ignore_term", [False, True])
def test_stopping_the_shell_leaves_no_child_that_can_continue_writing(tmp_path, ignore_term):
    marker = tmp_path / "child-kept-running"
    child = (
        "import os, signal, sys, time; from pathlib import Path; "
        f"signal.signal(signal.SIGTERM, {'signal.SIG_IGN' if ignore_term else 'signal.SIG_DFL'}); "
        "print(os.getpid(), flush=True); time.sleep(0.4); Path(sys.argv[1]).write_text('still running')"
    )
    parent = (
        "import subprocess, sys, time; "
        "subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2]]); time.sleep(30)"
    )
    proc = subprocess.Popen([sys.executable, "-c", parent, child, str(marker)],
                            stdout=subprocess.PIPE, text=True, start_new_session=True)
    try:
        assert proc.stdout.readline().strip().isdigit()  # the child has installed its signal handler
        stop_shell(proc)
        assert proc.poll() is not None
        time.sleep(0.5)
        assert not marker.exists()
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=2)
        proc.stdout.close()
