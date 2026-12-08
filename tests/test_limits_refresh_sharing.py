from concurrent.futures import ThreadPoolExecutor
import threading

from freehand import limits


def test_concurrent_limit_views_share_one_external_request(monkeypatch):
    entered, overlap, release = threading.Event(), threading.Event(), threading.Event()
    callers = threading.Barrier(2)
    calls = []

    def reader():
        calls.append(1)
        entered.set()
        if len(calls) > 1:
            overlap.set()
        assert release.wait(3)
        return {"state": "ok", "windows": []}

    monkeypatch.setitem(limits.READERS, "test-service", reader)
    limits._cache.pop("test-service", None)

    def read():
        callers.wait(timeout=3)
        return limits.read("test-service")

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(read) for _ in range(2)]
            assert entered.wait(3)
            overlap.wait(0.2)
            release.set()
            results = [job.result(timeout=3) for job in jobs]
        assert len(calls) == 1
        assert results[0] is results[1]
    finally:
        release.set()
        limits._cache.pop("test-service", None)
