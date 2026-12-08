"""Selecting one snapshot path must never select another file through Git pathspec syntax."""
from __future__ import annotations

import pytest

from freehand.snapshots import Snapshots


@pytest.fixture
def snapshots(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    saved = tmp_path / "session"
    saved.mkdir()
    return Snapshots(saved, work)


@pytest.mark.parametrize("name,other", [
    ("a*.txt", "another.txt"), ("a?.txt", "ab.txt"), ("a[bc].txt", "ab.txt"),
    (":(glob)*.txt", "other.txt"),
])
def test_restore_selected_literal_path_keeps_unselected_edits(snapshots, name, other):
    work = snapshots.workdir
    for path in (name, other):
        (work / path).write_text("before\n")
    before = snapshots.checkpoint("edit")
    for path in (name, other):
        (work / path).write_text("after\n")

    assert snapshots.restore_paths(before, [name]) == [("M", name)]
    assert (work / name).read_text() == "before\n"
    assert (work / other).read_text() == "after\n"


@pytest.mark.parametrize("name", ["a*.txt", ":(glob)*.txt"])
def test_safe_undo_keeps_later_edits_to_paths_matching_the_literal_name(snapshots, name):
    work = snapshots.workdir
    for path in (name, "another.txt"):
        (work / path).write_text("before\n")
    before = snapshots.checkpoint("edit one file")
    (work / name).write_text("agent\n")
    snapshots.finish(before, snapshots._commit("turn end"))
    (work / "another.txt").write_text("person\n")

    assert snapshots.undo(require_end=True)[1] == [("M", name)]
    assert (work / name).read_text() == "before\n"
    assert (work / "another.txt").read_text() == "person\n"


def test_single_path_diff_only_reports_the_selected_literal_file(snapshots):
    work = snapshots.workdir
    for name in ("a*.txt", "another.txt"):
        (work / name).write_text("before\n")
    before = snapshots.checkpoint("edit")
    for name in ("a*.txt", "another.txt"):
        (work / name).write_text("after\n")

    diff = snapshots.diff(before, path="a*.txt")
    assert [f["path"] for f in diff["files"]] == ["a*.txt"]
    assert "another.txt" not in diff["patch"]
