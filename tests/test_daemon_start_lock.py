"""Two desktop launches should discover one background service."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import threading

from freehand import daemon


def test_concurrent_ensure_starts_only_one_service(tmp_path, monkeypatch):
    state = {}
    starts = []
    entered = threading.Event()
    second = threading.Event()
    release = threading.Event()
    monkeypatch.setattr(daemon, "build_id", lambda: "test-build")
    monkeypatch.setattr(daemon, "read_state", lambda: dict(state) if state else None)
    monkeypatch.setattr(daemon, "ping", lambda value: {"build": "test-build", "busy": False})

    def start(*args, **kwargs):
        starts.append(1)
        (entered if len(starts) == 1 else second).set()
        assert release.wait(3)
        state.update(url="http://127.0.0.1:1/?token=test", token="test", build="test-build")

    monkeypatch.setattr(daemon.subprocess, "Popen", start)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(daemon.ensure, tmp_path)
        assert entered.wait(3)
        other = pool.submit(daemon.ensure, tmp_path)
        try:
            second.wait(.5)
        finally:
            release.set()
        results = [first.result(timeout=3), other.result(timeout=3)]
    assert len(starts) == 1
    assert results[0]["url"] == results[1]["url"]
    assert sorted(result["reused"] for result in results) == [False, True]
