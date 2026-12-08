"""Journal timestamps are not unique keys for message attachments."""
import pytest

from freehand import export
from test_workbench import client as _client

client = _client
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@pytest.mark.parametrize("stamp", [123.456, None])
def test_history_keeps_images_with_their_message_when_timestamps_collide(client, stamp):
    sid = client.request("/api/sessions", {})[1]["id"]
    controller = client.hub.controller(sid)
    first = export.store_image(controller.dir, PNG + b"first")
    controller.agent.journal("user", text="first image", images=1, ts=stamp)
    second = export.store_image(controller.dir, PNG + b"second")
    controller.agent.journal("user", text="second image", images=1, queued=True, ts=stamp)

    status, response = client.request(f"/api/sessions/{sid}")

    assert status == 200
    users = [entry for entry in response["history"] if entry["type"] == "user"]
    assert [entry["pictures"] for entry in users] == [[first.name], [second.name]]


def test_image_positions_stay_correct_after_a_rewind_with_colliding_timestamps(client):
    sid = client.request("/api/sessions", {})[1]["id"]
    controller = client.hub.controller(sid)
    first = export.store_image(controller.dir, PNG + b"first")
    controller.agent.journal("user", text="first image", images=1, ts=123)
    export.store_image(controller.dir, PNG + b"discarded")
    controller.agent.journal("user", text="discarded image", images=1, ts=123)
    controller.agent.journal("rewind", users=1)
    replacement = export.store_image(controller.dir, PNG + b"replacement")
    controller.agent.journal("user", text="replacement image", images=1, ts=123)

    status, response = client.request(f"/api/sessions/{sid}")

    assert status == 200
    users = [entry for entry in response["history"] if entry["type"] == "user"]
    assert [entry["pictures"] for entry in users] == [[first.name], [replacement.name]]
