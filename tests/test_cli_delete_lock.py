import pytest

from freehand import cli, session
from freehand.runtime import calltrace

fcntl = pytest.importorskip("fcntl")


def test_cli_delete_refuses_a_running_session_and_keeps_its_trace(tmp_path, capsys):
    directory = session.create(tmp_path, interactive=True)
    state = directory / ".state"
    state.mkdir()
    trace = calltrace.trace_dir(directory)
    calltrace.Trace(trace).put({"record": "keep"})
    before = (directory / "config.json").read_bytes()
    with (state / "session.lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert cli.main(["sessions", "rm", directory.name, "-y"]) == 1
        assert (directory / "config.json").read_bytes() == before
        assert trace.is_dir()
    assert "working" in capsys.readouterr().err
    assert cli.main(["sessions", "rm", directory.name, "-y"]) == 0
    assert not directory.exists() and not trace.exists()
