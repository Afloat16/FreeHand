"""Removing a linked worktree keeps sessions and terminals in its child folders safe."""
from pathlib import Path

import pytest

from freehand import session
import test_workbench
from test_workbench import create, git, post

client = test_workbench.client


def linked_worktree(client, tmp_path):
    root = client.hub.cwd
    git(root, "init", "-b", "main")
    (root / "src").mkdir()
    (root / "src" / "keep.txt").write_text("still needed\n")
    git(root, "add", ".")
    git(root, "commit", "-m", "initial")
    target = tmp_path / "work"
    git(root, "worktree", "add", "-b", "task", str(target))
    session.set_trust(target, True)
    return create(client), target


@pytest.mark.parametrize("open_here", [False, True])
def test_worktree_removal_keeps_sessions_in_subdirectories(client, tmp_path, open_here):
    sid, target = linked_worktree(client, tmp_path)
    if open_here:
        status, made = client.request("/api/sessions", {"cwd": str(target / "src")})
        assert status == 200, made
        owner = made["id"]
    else:
        # A CLI session is on disk even when this server has never opened its controller.
        owner = session.create(target / "src", interactive=True).name
    status, refused = post(client, "git", sid, action="worktree-remove", path=str(target), confirm=True)
    assert status == 409, refused
    assert "Move active conversations to Trash" in refused["error"]
    assert (target / "src" / "keep.txt").read_text() == "still needed\n"

    sibling = tmp_path / "work-extra"
    sibling.mkdir()
    session.create(sibling, interactive=True)
    assert client.request(f"/api/sessions/{owner}/delete", {})[0] == 200
    status, removed = post(client, "git", sid, action="worktree-remove", path=str(target), confirm=True)
    assert status == 200, removed
    assert not target.exists() and sibling.is_dir()


@pytest.mark.parametrize("activity", ["turn", "terminal"])
def test_worktree_removal_checks_child_activity_before_deleting(client, tmp_path, activity):
    sid, target = linked_worktree(client, tmp_path)
    status, made = client.request("/api/sessions", {"cwd": str(target / "src")})
    assert status == 200, made
    controller = client.hub.controller(made["id"])
    if activity == "turn":
        controller.busy = True
    else:
        status, terminal = post(client, "terminal", made["id"], action="start")
        assert status == 200, terminal
    try:
        status, refused = post(client, "git", sid, action="worktree-remove", path=str(target), confirm=True)
        assert status == 409, refused
        assert ("model is done" if activity == "turn" else "Close terminals") in refused["error"]
        assert (target / "src" / "keep.txt").read_text() == "still needed\n"
    finally:
        controller.busy = False
        if activity == "terminal":
            client.hub.workbench.terminals[terminal["id"]].close()


def test_worktree_removal_resolves_session_directory_links(client, tmp_path):
    sid, target = linked_worktree(client, tmp_path)
    alias = tmp_path / "linked-src"
    try:
        alias.symlink_to(target / "src", target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks are unavailable")
    owner = session.create(alias, interactive=True)
    assert Path(session.info(owner)["cwd"]) == alias
    status, refused = post(client, "git", sid, action="worktree-remove", path=str(target), confirm=True)
    assert status == 409, refused
    assert (target / "src" / "keep.txt").read_text() == "still needed\n"
