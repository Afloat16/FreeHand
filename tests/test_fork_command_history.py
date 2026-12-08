"""A fork's command history stays readable when the original conversation is removed."""
from __future__ import annotations

import json
import shutil

import pytest

from freehand import export, session
from freehand.control import Controller
from freehand.runtime.agent import Agent


@pytest.mark.parametrize("web", [False, True])
def test_fork_owns_its_command_output_after_the_original_is_deleted(tmp_path, monkeypatch, web):
    original = session.create(tmp_path, interactive=True)
    agent = Agent(original)
    agent.log_to_stderr = False
    agent.start()
    agent.items = [agent.provider.user([{"type": "input_text", "text": "show the output"}])]
    agent.journal("user", text="show the output")
    command = "printf 'command output kept in the fork'"
    agent.journal("tool_call", tool="bash", args=json.dumps({"command": command}))
    agent.tool_bash({"command": command}, 1)
    agent.save_transcript()
    agent.save_meta()
    old_journal = (original / "log" / "journal.jsonl").read_bytes()
    monkeypatch.setattr(Controller, "watch", lambda self: None)

    copied = Controller(original, tmp_path).branch(0) if web else session.fork(original)

    assert (original / "log" / "journal.jsonl").read_bytes() == old_journal
    shutil.rmtree(original)
    entry = next(e for e in export.timeline(copied) if e["kind"] == "bash")
    assert export.bash_output(entry) == "command output kept in the fork"
    assert entry["result"]["output"].startswith(str(copied / "log" / "outputs") + "/")
