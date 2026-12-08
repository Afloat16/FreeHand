"""Concurrent terminals must not splice one project's message into another's history entry."""
import builtins
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread

from freehand import inputs


def test_concurrent_history_writes_keep_each_complete_message(tmp_path, monkeypatch):
    path = tmp_path / "history"
    paused, other_done = Event(), Event()
    messages = ["from a\n" + "a" * 20_000, "from b\n" + "b" * 20_000]

    class AppendFile:
        def __init__(self, stream):
            self.stream, self.writes = stream, 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.stream.close()

        def write(self, data):
            self.stream.write(data)
            self.stream.flush()
            self.writes += 1
            if current_thread().name.startswith("first-history") and self.writes == 1:
                paused.set()
                assert other_done.wait(5)

    def append_open(file, mode="r", *args, **kwargs):
        stream = builtins.open(file, mode, *args, **kwargs)
        return AppendFile(stream) if file == str(path) and mode == "ab" else stream

    monkeypatch.setattr(inputs, "open", append_open, raising=False)
    first = inputs.ProjectHistory(str(path), tmp_path / "a")
    second = inputs.ProjectHistory(str(path), tmp_path / "b")
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="first-history") as pool:
        write = pool.submit(first.store_string, messages[0])
        try:
            assert paused.wait(5)
            second.store_string(messages[1])
        finally:
            other_done.set()
        write.result(timeout=5)

    assert list(first.load_history_strings()) == messages
    assert list(second.load_history_strings()) == list(reversed(messages))
