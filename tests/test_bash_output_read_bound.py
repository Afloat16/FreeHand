"""Detached writers cannot make reading a completed bash result unbounded."""
import builtins
from pathlib import Path

import pytest

from fakes import load_runtime, make_session


@pytest.mark.parametrize("initial_size", [100, 4_100_000])
def test_bash_reads_a_bounded_snapshot_while_detached_output_grows(tmp_path, monkeypatch, initial_size):
    home = make_session(tmp_path, "http://unused.invalid")
    runtime = load_runtime(home)
    agent = runtime.Agent(home)
    agent.start()
    outfile = agent.out_path(1)
    bytes_read = []

    class RecordingReader:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.stream.close()

        def read(self, *args):
            data = self.stream.read(*args)
            bytes_read.append(len(data))
            return data

        def seek(self, *args):
            return self.stream.seek(*args)

    def growing_open(file, mode="r", *args, **kwargs):
        if Path(file) == outfile and mode == "rb":
            with builtins.open(file, "ab") as writer:
                writer.write(b"detached" * 600_000)
            return RecordingReader(builtins.open(file, mode, *args, **kwargs))
        return builtins.open(file, mode, *args, **kwargs)

    monkeypatch.setattr(runtime, "open", growing_open, raising=False)
    result = agent.tool_bash({"command": f"head -c {initial_size} /dev/zero"}, 1)

    assert "[exit 0" in result
    assert sum(bytes_read) <= 4_000_000
    assert outfile.stat().st_size > initial_size + 4_000_000
