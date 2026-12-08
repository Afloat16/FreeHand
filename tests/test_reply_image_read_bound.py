"""A renderer writing an image must not race past the preview's byte budget."""
import base64
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote

import pytest

from freehand.control import Controller
from test_workbench import client as _client

client = _client


def test_reply_image_still_enforces_limit_when_file_grows_after_stat(client, monkeypatch):
    path = client.hub.cwd / "growing.png"
    path.write_bytes(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="))
    sid = client.request("/api/sessions", {})[1]["id"]
    monkeypatch.setattr(Controller, "IMAGE_FILE_MAX", 100)
    real_open = Path.open

    def growing_open(file, mode="r", *args, **kwargs):
        if file == path and mode == "rb":
            with real_open(file, "ab") as writer:
                writer.write(b"x" * 200)
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", growing_open)
    route = f"/api/sessions/{sid}/file?path=" + quote(str(path), safe="")
    with pytest.raises(HTTPError) as error:
        client.raw(route)
    assert error.value.code == 413
    assert b"too large" in error.value.read()
