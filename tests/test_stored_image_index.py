import json

from freehand import control, export, server
from test_inputs import PNG


def test_replay_ignores_unrelated_files_and_orders_attachment_numbers(tmp_path):
    images = tmp_path / "images"
    images.mkdir()
    for name in ("9999.png", "10000.png"):
        (images / name).write_bytes(PNG)
    (images / ".DS_Store").write_bytes(b"desktop metadata")
    (images / "notes.txt").write_text("not an attachment", encoding="utf-8")
    (images / "0001.png").mkdir()
    (tmp_path / "log").mkdir()
    events = [{"kind": "user", "text": "first", "images": 1, "ts": 1},
              {"kind": "user", "text": "second", "images": 1, "ts": 2}]
    (tmp_path / "log" / "journal.jsonl").write_text("\n".join(map(json.dumps, events)), encoding="utf-8")

    assert [path.name for path in export.stored_images(tmp_path)] == ["9999.png", "10000.png"]
    assert [event["pictures"] for event in control.history(tmp_path)] == [["9999.png"], ["10000.png"]]
    assert server.PICTURE.fullmatch("10000.png")
