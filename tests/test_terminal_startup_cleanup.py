"""An unsuccessful PTY setup must not consume a pair of file descriptors."""
from __future__ import annotations

import pytest

from freehand import terminals

fcntl = pytest.importorskip("fcntl")           # the PTY of POSIX; Windows has a pseudo console, see test_osutil


@pytest.mark.parametrize("step", ["blocking", "size"])
def test_failed_terminal_setup_closes_both_pty_descriptors(tmp_path, monkeypatch, step):
    closed = []
    monkeypatch.setattr(terminals.os, "openpty", lambda: (101, 102))
    monkeypatch.setattr(terminals.os, "close", closed.append)

    def fail(*args):
        raise OSError("cannot configure PTY")

    monkeypatch.setattr(terminals.os, "set_blocking", fail if step == "blocking" else lambda *args: None)
    monkeypatch.setattr(fcntl, "ioctl", fail)
    with pytest.raises(OSError, match="cannot configure PTY"):
        terminals.Terminal(tmp_path, "session")
    assert sorted(closed) == [101, 102]


def test_terminal_handles_high_numbered_pty_descriptors(monkeypatch):
    import threading
    from unittest.mock import Mock

    if not hasattr(terminals.select, "poll"):
        pytest.skip("poll unavailable")
    term = terminals.Terminal.__new__(terminals.Terminal)
    term.console, term.fd, term.lock = False, 4096, threading.Lock()
    term.process, term.output, term.offset = Mock(), "", 0
    poller = Mock()
    monkeypatch.setattr(terminals.select, "poll", lambda: poller)
    monkeypatch.setattr(terminals.os, "read", Mock(side_effect=[b"ok", b""]))
    monkeypatch.setattr(terminals.os, "close", Mock())
    term._read()
    poller.register.assert_called_with(4096, terminals.select.POLLIN)
    assert term.output == "ok"
