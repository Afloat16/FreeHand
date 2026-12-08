"""Merge-back must not abort a merge the person already started in the main folder."""
from pathlib import Path

from test_gitflow import client as _client, repo
from test_workbench import git, post

client = _client


def test_merge_back_preserves_a_pending_merge_with_a_clean_index(client):
    cwd = client.hub.cwd
    repo(cwd)
    git(cwd, "switch", "-c", "pending-merge")
    git(cwd, "commit", "--allow-empty", "-m", "metadata-only change")
    git(cwd, "switch", "main")
    status, data = client.request("/api/sessions", {"cwd": str(cwd), "worktree": {"branch": "fh/task"}})
    assert status == 200, data
    sid = data["id"]
    work = client.hub.controller(sid).cwd
    (work / "b.txt").write_text("worktree change\n")
    git(work, "add", "b.txt")
    git(work, "commit", "-m", "worktree change")
    git(cwd, "merge", "--no-ff", "--no-commit", "pending-merge")
    assert git(cwd, "status", "--porcelain=v1") == ""
    marker = Path(git(cwd, "rev-parse", "--absolute-git-dir").strip()) / "MERGE_HEAD"
    before = marker.read_bytes()

    status, response = post(client, "git", sid, action="merge-back", confirm=True)

    assert status == 409, response
    assert marker.exists(), "Merge-back aborted the person's existing merge"
    assert marker.read_bytes() == before
    assert not (cwd / "b.txt").exists()
