"""Escaped request IDs remain valid JSON when they contain unpaired surrogates."""
from __future__ import annotations

import json

import pytest

from test_acp import Peer


@pytest.mark.parametrize("rid", ["request-\ud800", "request-\udcff", "你好-\udcff-😀"])
def test_stdio_preserves_escaped_unicode_request_ids(rid):
    peer = Peer()
    try:
        peer.proc.stdin.write((json.dumps({"jsonrpc": "2.0", "id": rid, "method": "unknown"}) + "\n").encode())
        peer.proc.stdin.flush()
        assert peer.response(rid)["error"]["code"] == -32600
        assert peer.initialize()["protocolVersion"] == 1
    finally:
        peer.close()
