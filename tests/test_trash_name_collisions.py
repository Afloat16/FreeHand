"""Repeatedly trashed copies of one session remain separate, restorable entries."""
from __future__ import annotations

from freehand import session


def test_repeated_trash_names_in_one_second_do_not_nest_or_replace_sessions(tmp_path, monkeypatch):
    monkeypatch.setattr(session.time, "time", lambda: 1796600000.0)
    source = tmp_path / "same-session"
    moved = []

    for n in range(4):
        source.mkdir()
        (source / "message.txt").write_text(f"copy {n}")
        moved.append(session.trash(source))

    assert len(set(moved)) == 4
    assert all(path.parent == session.auth.home() / "trash" for path in moved)
    assert [path.joinpath("message.txt").read_text() for path in moved] == [f"copy {n}" for n in range(4)]
    assert not any(path.joinpath(source.name).exists() for path in moved)
