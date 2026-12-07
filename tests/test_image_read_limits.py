"""Image attachments must respect the byte limit while reading, not only after it."""
from pathlib import Path

import pytest

from freehand import inputs


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def test_image_read_stops_after_the_limit(tmp_path, monkeypatch):
    path = tmp_path / "large.png"
    path.write_bytes(PNG * 1000)
    original = Path.open
    sizes = []

    class LimitedRead:
        def __enter__(self):
            self.stream = original(path, "rb")
            return self

        def __exit__(self, *args):
            self.stream.close()

        def read(self, size=-1):
            sizes.append(size)
            assert 0 <= size <= len(PNG) + 1, "oversized images must not be read in full"
            return self.stream.read(size)

    monkeypatch.setattr(Path, "open", lambda p, *a, **kw: LimitedRead() if p == path else original(p, *a, **kw))
    images, problems = inputs.find_images("large.png", tmp_path, max_bytes=len(PNG))
    assert images == [] and problems == [f"{path} was not attached (too large)"]
    assert sizes == [len(PNG) + 1]


@pytest.mark.parametrize("extra", [b"", b"x"])
def test_an_image_exactly_at_the_limit_is_accepted(tmp_path, extra):
    path = tmp_path / "shot.png"
    path.write_bytes(PNG + extra)
    images, problems = inputs.find_images("shot.png", tmp_path, max_bytes=len(PNG))
    assert bool(images) is (not extra)
    assert bool(problems) is bool(extra)


@pytest.mark.parametrize("error", [PermissionError("read denied"), FileNotFoundError("removed during send")])
def test_unreadable_image_does_not_discard_other_attachments(tmp_path, monkeypatch, error):
    lost, kept = tmp_path / "lost.png", tmp_path / "kept.png"
    lost.write_bytes(PNG)
    kept.write_bytes(PNG)
    original = Path.open

    def read(path, *args, **kwargs):
        if path == lost:
            raise error
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", read)
    images, problems = inputs.find_images("lost.png kept.png", tmp_path)
    assert [path for path, _ in images] == [kept]
    assert len(problems) == 1 and str(lost) in problems[0] and "not attached" in problems[0]
