"""Simultaneous desktop launches should discover one background server."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
import threading
from types import SimpleNamespace

import pytest

from freehand import daemon


@pytest.mark.skipif(os.name != "posix", reason="daemon launch serialization uses POSIX file locks")
def test_concurrent_launches_start_one_server_and_reuse_it(tmp_path, monkeypatch):
    state = None
    starts = []
    entered, release, second_done = threading.Event(), threading.Event(), threading.Event()
    build = "concurrent-launch-test"
    monkeypatch.setattr(daemon, "build_id", lambda: build)
    monkeypatch.setattr(daemon, "read_state", lambda: state)
    monkeypatch.setattr(daemon, "ping", lambda _: {"build": build, "busy": False})

    def start(*args, **kwargs):
        nonlocal state
        n = len(starts) + 1
        starts.append(n)
        if n == 1:
            entered.set()
            assert release.wait(3)
        state = {"url": f"http://127.0.0.1:{10000 + n}/?token=offline", "build": build, "token": "offline"}
        return SimpleNamespace(poll=lambda: None)

    def second_launch():
        result = daemon.ensure(tmp_path)
        second_done.set()
        return result

    monkeypatch.setattr(daemon.subprocess, "Popen", start)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(daemon.ensure, tmp_path)
        try:
            assert entered.wait(3)
            second = pool.submit(second_launch)
            second_done.wait(.2)
        finally:
            release.set()
        results = [first.result(timeout=3), second.result(timeout=3)]

    assert starts == [1]
    assert len({result["url"] for result in results}) == 1
    assert sorted(result["reused"] for result in results) == [False, True]
