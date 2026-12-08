"""A link is a small snapshot entry even when its target is a large model or dataset."""
from __future__ import annotations

import pytest

from freehand.snapshots import MAX_FILE_BYTES, Snapshots


@pytest.mark.parametrize("delete", [False, True])
def test_undo_restores_a_symlink_to_a_large_file_without_copying_its_target(tmp_path, delete):
    work = tmp_path / "work"
    work.mkdir()
    saved = tmp_path / "session"
    saved.mkdir()
    large = tmp_path / "model.bin"
    large.write_bytes(b"x" * (MAX_FILE_BYTES + 1))
    link = work / "model.bin"
    link.symlink_to(large)
    # Ordinary large files are still excluded.
    (work / "large.bin").write_bytes(b"y" * (MAX_FILE_BYTES + 1))
    snapshots = Snapshots(saved, work)
    assert snapshots.checkpoint("change model link")

    link.unlink()
    if not delete:
        link.symlink_to(tmp_path / "another-model.bin")
    snapshots.undo()

    assert link.is_symlink() and link.readlink() == large
    assert large.read_bytes() == b"x" * (MAX_FILE_BYTES + 1)
    assert snapshots._git("ls-files", "-z").split("\0") == ["model.bin", ""]
