"""Two terminals must keep multiline history entries and their project headers together."""
from __future__ import annotations

import builtins
from concurrent.futures import ThreadPoolExecutor
import os
import threading

import pytest

from freehand import inputs


@pytest.mark.skipif(os.name != "posix", reason="shared history uses POSIX file locks")
def test_concurrent_history_appends_keep_each_message_with_its_project(tmp_path, monkeypatch):
    path = tmp_path / "history"
    first = inputs.ProjectHistory(str(path), tmp_path / "first")
    second = inputs.ProjectHistory(str(path), tmp_path / "second")
    first_text = "first " + "x" * 10000 + "\nfirst continuation"
    entered, release, second_done = threading.Event(), threading.Event(), threading.Event()
    owner = []

    class PausedWriter:
        def __init__(self, file):
            self.file = file
            self.paused = False

        def __getattr__(self, name):
            return getattr(self.file, name)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.file.close()

        def write(self, data):
            result = self.file.write(data)
            if not self.paused and len(data) > 8192:
                self.file.flush()
                self.paused = True
                entered.set()
                assert release.wait(3)
            return result

    def open_history(name, mode="r", *args, **kwargs):
        file = builtins.open(name, mode, *args, **kwargs)
        return PausedWriter(file) if mode == "ab" and threading.get_ident() in owner else file

    def append_first():
        owner.append(threading.get_ident())
        first.store_string(first_text)

    def append_second():
        second.store_string("second line\nsecond continuation")
        second_done.set()

    monkeypatch.setattr(inputs, "open", open_history, raising=False)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(append_first)
        try:
            assert entered.wait(3)
            b = pool.submit(append_second)
            second_done.wait(.2)
        finally:
            release.set()
        a.result(timeout=3)
        b.result(timeout=3)

    assert list(first.load_history_strings()) == [
        first_text, "second line\nsecond continuation",
    ]
    assert list(second.load_history_strings()) == [
        "second line\nsecond continuation", first_text,
    ]
