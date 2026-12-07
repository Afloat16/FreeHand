"""An interrupted snapshot-index save must not erase the session's undo history."""
from __future__ import annotations

from pathlib import Path

import pytest

from freehand.snapshots import Snapshots


@pytest.mark.parametrize("operation", ["checkpoint", "finish"])
def test_interrupted_snapshot_index_save_keeps_previous_undo_history(tmp_path, monkeypatch, operation):
    work = tmp_path / "project"
    work.mkdir()
    saved = tmp_path / "session"
    saved.mkdir()
    file = work / "notes.txt"
    file.write_text("before\n")
    snaps = Snapshots(saved, work)
    first = snaps.checkpoint("original turn")
    original = snaps.index.read_bytes()
    file.write_text("after\n")
    write_text = Path.write_text

    def interrupted(path, text, *args, **kwargs):
        if path.parent == saved and "snapshots.json" in path.name:
            write_text(path, text[:8], *args, **kwargs)
            raise OSError("simulated interrupted write")
        return write_text(path, text, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", interrupted)
        with pytest.raises(OSError, match="interrupted write"):
            if operation == "checkpoint":
                snaps.checkpoint("next turn")
            else:
                snaps.finish(first, snaps._commit("turn finished"))

    assert snaps.index.read_bytes() == original
    assert snaps.entries()[0]["commit"] == first
    snaps.undo()
    assert file.read_text() == "before\n"
