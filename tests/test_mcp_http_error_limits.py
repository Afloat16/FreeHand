"""A short MCP error diagnostic does not require downloading the whole error response."""
from __future__ import annotations

import io
import urllib.error

import pytest

from freehand import mcp


@pytest.mark.parametrize("detail", ["x" * 10000, "\U0001f30d" * 10000], ids=["ascii", "utf8"])
def test_http_error_reads_only_a_bounded_diagnostic_and_closes_the_body(monkeypatch, detail):
    class Body(io.BytesIO):
        total_read = 0

        def read(self, size=-1):
            data = super().read(size)
            self.total_read += len(data)
            return data

    body = Body(detail.encode())
    error = urllib.error.HTTPError("http://localhost/mcp", 503, "Unavailable", {}, body)

    def unavailable(*args, **kwargs):
        raise error

    monkeypatch.setattr(mcp.urllib.request, "urlopen", unavailable)
    with pytest.raises(mcp.McpError) as caught:
        mcp.Http({"url": "http://localhost/mcp"}).send({"id": 1, "method": "initialize"})

    assert str(caught.value) == "the server answered HTTP 503: " + detail[:500]
    assert body.total_read <= 2000
    assert body.closed
