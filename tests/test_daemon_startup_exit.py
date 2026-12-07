"""A failed daemon process should report its startup log without waiting 45 seconds."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from freehand import daemon


def test_daemon_startup_stops_waiting_when_the_child_has_exited(tmp_path, monkeypatch):
    monkeypatch.setattr(daemon, "build_id", lambda: "test-build")
    monkeypatch.setattr(daemon, "read_state", lambda: None)

    def failed_child(*args, **kwargs):
        kwargs["stderr"].write(b"invalid startup setting\n")
        kwargs["stderr"].flush()
        return SimpleNamespace(poll=lambda: 2)

    def no_wait(seconds):
        pytest.fail("waited for a daemon process that had already exited")

    monkeypatch.setattr(daemon.subprocess, "Popen", failed_child)
    monkeypatch.setattr(daemon.time, "sleep", no_wait)

    with pytest.raises(RuntimeError, match="invalid startup setting"):
        daemon.ensure(tmp_path)
