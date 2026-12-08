"""Images named by local file URIs use the same decoding as document links."""
import base64
from urllib.parse import quote

import pytest

from test_workbench import client as _client

client = _client
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")


@pytest.mark.parametrize("authority", ["", "localhost"])
def test_reply_image_accepts_percent_encoded_local_file_uri(client, authority):
    path = client.hub.cwd / "screen shot 中文.png"
    path.write_bytes(PNG)
    sid = client.request("/api/sessions", {})[1]["id"]
    uri = path.as_uri().replace("file://", "file://" + authority, 1)
    route = f"/api/sessions/{sid}/file?path=" + quote(uri, safe="")

    headers, body = client.raw(route)
    assert headers["Content-Type"] == "image/png"
    assert body == PNG


def test_reply_image_preserves_a_literal_percent_encoded_filename(client):
    path = client.hub.cwd / "screen%20shot.png"
    path.write_bytes(PNG)
    sid = client.request("/api/sessions", {})[1]["id"]
    route = f"/api/sessions/{sid}/file?path=" + quote(str(path), safe="")
    assert client.raw(route)[1] == PNG
