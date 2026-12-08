from concurrent.futures import ThreadPoolExecutor
import threading

from freehand import session, workbench


def test_saving_scripts_in_two_projects_preserves_both(monkeypatch):
    session.write_settings({"theme": "dark"})
    read = session.read_settings
    first_reads = threading.Barrier(2)
    local = threading.local()

    def read_together():
        data = read()
        if not getattr(local, "read", False):
            local.read = True
            try:
                first_reads.wait(timeout=0.2)
            except threading.BrokenBarrierError:
                pass
        return data

    monkeypatch.setattr(session, "read_settings", read_together)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(workbench.save_scripts, project, [{"name": "Test", "command": "pytest"}])
                for project in ("/project-a", "/project-b")]
        for job in jobs:
            job.result(timeout=5)
    saved = read()
    assert set(saved["project_scripts"]) == {"/project-a", "/project-b"}
    assert saved["theme"] == "dark"
