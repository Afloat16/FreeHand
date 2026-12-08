"""The isolated document origin supports the byte requests used to seek local media."""
import pytest

from test_html_preview import client as _client, document as _document, fetch

client, document = _client, _document


@pytest.mark.parametrize("value, expected, content_range", [
    ("bytes=3-6", b"3456", "bytes 3-6/10"),
    ("bytes=7-", b"789", "bytes 7-9/10"),
    ("bytes=-3", b"789", "bytes 7-9/10"),
    ("bytes=8-99", b"89", "bytes 8-9/10"),
])
def test_preview_media_seeks_return_only_the_requested_bytes(document, value, expected, content_range):
    _, folder, info = document
    (folder / "clip.mp4").write_bytes(b"0123456789")
    url = info["preview_url"].rsplit("/", 1)[0] + "/clip.mp4"

    status, headers, body = fetch(url, headers={"Range": value})

    assert status == 206
    assert body == expected
    assert headers["Content-Range"] == content_range
    assert int(headers["Content-Length"]) == len(expected)
    assert headers["Accept-Ranges"] == "bytes"
    assert "sandbox allow-scripts" in headers["Content-Security-Policy"]


@pytest.mark.parametrize("value", ["bytes=10-", "bytes=-0", "bytes=6-3"])
def test_preview_rejects_unsatisfiable_media_ranges(document, value):
    _, folder, info = document
    (folder / "clip.mp4").write_bytes(b"0123456789")
    url = info["preview_url"].rsplit("/", 1)[0] + "/clip.mp4"
    status, headers, _ = fetch(url, headers={"Range": value})
    assert status == 416
    assert headers["Content-Range"] == "bytes */10"


def test_preview_ignores_unvalidated_if_range_and_keeps_file_boundaries(document):
    _, folder, info = document
    (folder / "clip.mp4").write_bytes(b"0123456789")
    base = info["preview_url"].rsplit("/", 1)[0] + "/"
    status, headers, body = fetch(base + "clip.mp4", headers={"Range": "bytes=3-6", "If-Range": '"old"'})
    assert status == 200 and body == b"0123456789"
    assert "Content-Range" not in headers
    assert fetch(base + "../outside.mp4", headers={"Range": "bytes=0-1"})[0] == 404
