"""The Git action preview names the exact files it is going to commit."""
from __future__ import annotations

import pytest

from freehand import gitflow
from test_gitflow import repo
from test_workbench import git


@pytest.mark.parametrize("name", [
    "before -> after.txt", '"quoted"', "back\\slash.txt", "two\nlines.txt", "说明.txt",
])
def test_summary_preserves_untracked_names(tmp_path, name):
    repo(tmp_path)
    (tmp_path / name).write_text("new file\n")

    summary = gitflow.summary(tmp_path, pr=False)

    assert summary["changes"] == 1
    assert summary["changed"] == [name]


def test_summary_counts_a_rename_once_and_uses_its_destination(tmp_path):
    repo(tmp_path)
    destination = 'new -> "name"\n.txt'
    git(tmp_path, "mv", "a.txt", destination)
    (tmp_path / "z.txt").write_text("another change\n")

    summary = gitflow.summary(tmp_path, pr=False)

    assert summary["changes"] == 2
    assert summary["changed"] == [destination, "z.txt"]
