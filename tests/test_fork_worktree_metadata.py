"""Branching a conversation does not make its linked worktree a separate project."""
from __future__ import annotations

import json

import pytest

from freehand import session
from freehand.control import Controller
from freehand.runtime.agent import Agent


@pytest.mark.parametrize("web", [False, True])
@pytest.mark.parametrize("kind", ["worktree", "ordinary", "no-project"])
def test_fork_keeps_project_identity_and_worktree_details(tmp_path, monkeypatch, web, kind):
    project, work = tmp_path / "project", tmp_path / "linked-worktree"
    project.mkdir()
    work.mkdir()
    details = {"project": project, "branch": "feature", "base": "main"} if kind == "worktree" else None
    original = session.create(work, interactive=True, worktree=details, project=kind != "no-project")
    agent = Agent(original)
    agent.log_to_stderr = False
    agent.start()
    agent.items = [agent.provider.user([{"type": "input_text", "text": "remember this"}])]
    agent.journal("user", text="remember this")
    agent.save_transcript()
    agent.save_meta()
    before = (original / "session.json").read_bytes()
    monkeypatch.setattr(Controller, "watch", lambda self: None)

    branch = Controller(original, work).branch(0) if web else session.fork(original)

    old, copied = session.info(original), session.info(branch)
    assert copied["id"] != old["id"]
    assert copied["cwd"] == old["cwd"]
    assert copied["project"] == old["project"]
    assert copied.get("worktree") == old.get("worktree")
    assert json.loads((branch / "config.json").read_text())["workdir"] == str(work)
    assert (original / "session.json").read_bytes() == before
