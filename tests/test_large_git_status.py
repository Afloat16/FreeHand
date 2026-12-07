"""Large NUL-delimited status lists retain rename sources and every following file."""
from __future__ import annotations

from freehand import workbench


def test_large_status_retains_all_records_after_a_rename(tmp_path, monkeypatch):
    names = [f"file-{n:05d}.txt" for n in range(10000)]
    payload = 'R  new\n"name".txt\0old -> name.txt\0' + "".join(f"?? {name}\0" for name in names)

    def git(cwd, *args, **kwargs):
        if args[:2] == ("rev-parse", "--show-toplevel"):
            return str(tmp_path) + "\n"
        if args[0] == "status":
            return payload
        if args[:2] == ("rev-parse", "--abbrev-ref"):
            raise workbench.WorkbenchError("no upstream")
        return ""

    monkeypatch.setattr(workbench, "git", git)

    files = workbench.git_status(tmp_path)["files"]

    assert files[0] == {"index": "R", "worktree": " ", "path": 'new\n"name".txt', "from": "old -> name.txt"}
    assert [row["path"] for row in files[1:]] == names
    assert all(row["from"] is None for row in files[1:])
