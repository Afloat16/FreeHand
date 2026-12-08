from pathlib import Path
from types import SimpleNamespace

from freehand import inputs, ui
from test_inputs import PNG


def test_unreadable_image_reports_a_problem_and_keeps_other_attachments(tmp_path, monkeypatch):
    bad = tmp_path / "unreadable.png"
    good = tmp_path / "good.png"
    bad.write_bytes(PNG)
    good.write_bytes(PNG)
    read = Path.read_bytes

    def unreadable(path):
        if path == bad:
            raise PermissionError("file permissions changed")
        return read(path)

    monkeypatch.setattr(Path, "read_bytes", unreadable)
    found, problems = inputs.find_images("unreadable.png good.png", tmp_path)
    assert [path for path, _ in found] == [good]
    assert len(problems) == 1 and "unreadable.png" in problems[0] and "not attached" in problems[0]


def test_compose_uses_the_validated_image_even_if_the_file_disappears(tmp_path, monkeypatch):
    path = tmp_path / "shot.png"
    path.write_bytes(PNG)
    scan = inputs.find_images

    def scan_then_remove(*args, **kwargs):
        result = scan(*args, **kwargs)
        path.unlink()
        return result

    monkeypatch.setattr(inputs, "find_images", scan_then_remove)
    screen = object.__new__(ui.Interactive)
    screen.cwd, screen.images = tmp_path, {}
    screen.agent = SimpleNamespace(cfg={})
    screen.expand_pastes = lambda text: text
    text, images, labels, problems = screen.compose("shot.png")
    assert text == "shot.png" and images == [("shot.png", PNG)]
    assert labels and problems == []
