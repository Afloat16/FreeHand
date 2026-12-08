import base64

import pytest

from freehand.control import IMAGES_MAX
from test_inputs import PNG
from test_workbench import client as _client, create

client = _client


@pytest.mark.parametrize("images", [
    [{"name": "broken.png", "data": base64.b64encode(b"not an image").decode()}],
    [{"name": "ok.png", "data": base64.b64encode(PNG).decode()}] * (IMAGES_MAX + 1),
])
def test_invalid_attachment_list_rejects_the_whole_message(client, monkeypatch, images):
    sid = create(client)
    sent = []
    monkeypatch.setattr(client.hub.controller(sid), "send", lambda *args, **kwargs: sent.append(args) or "started")

    status, result = client.request(f"/api/sessions/{sid}/message", {"text": "inspect all images", "images": images})

    assert status in (400, 413), result
    assert sent == []


def test_uploaded_and_resubmitted_images_share_the_count_limit(client, monkeypatch):
    sid = create(client)
    controller = client.hub.controller(sid)
    folder = controller.dir / "images"
    folder.mkdir()
    (folder / "0001.png").write_bytes(PNG)
    sent = []
    monkeypatch.setattr(controller, "send", lambda *args, **kwargs: sent.append(args) or "started")
    images = [{"name": "ok.png", "data": base64.b64encode(PNG).decode()}] * IMAGES_MAX
    status, result = client.request(f"/api/sessions/{sid}/message",
                                    {"text": "compare", "images": images, "pictures": ["0001.png"]})
    assert status == 413, result
    assert sent == []
