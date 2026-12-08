"""A deeply nested client message must not terminate the ACP connection."""
from __future__ import annotations

import json
import sys

from freehand.acp import Server


def test_deep_json_returns_a_parse_error_and_connection_stays_usable():
    messages = []
    server = Server(messages.append)
    depth = sys.getrecursionlimit() * 10
    server.receive(b"[" * depth + b'"private-client-value"' + b"]" * depth)
    assert messages == [{"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}]
    server.receive(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                               "params": {"protocolVersion": 1}}).encode())
    assert messages[-1]["result"]["protocolVersion"] == 1
