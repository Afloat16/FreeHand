"""Oversized worker replies terminate cleanly rather than becoming partial JSON."""
from __future__ import annotations

import sys
import threading

import pytest

from freehand import acp_mcp, mcp


SERVER = '''import json, sys
for line in sys.stdin:
    message = json.loads(line)
    if "id" not in message:
        continue
    if message["method"] == "initialize":
        result = {"protocolVersion": "2025-06-18", "capabilities": {}}
    else:
        count = 4096 if message.get("params", {}).get("name") == "large" else 2
        result = {"content": [{"type": "text", "text": "x" * count}]}
    print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)
'''


def test_oversized_reply_reaps_worker_and_reader_and_allows_a_fresh_request(monkeypatch):
    monkeypatch.setattr(acp_mcp, "MAX_BYTES", 512)
    readers = []
    start = threading.Thread

    def thread(*args, **kwargs):
        value = start(*args, **kwargs)
        readers.append(value)
        return value

    monkeypatch.setattr(acp_mcp.threading, "Thread", thread)
    slot = acp_mcp.Slot("local", {"command": sys.executable, "args": ["-u", "-c", SERVER]})
    try:
        with pytest.raises(mcp.McpError, match="reply exceeds"):
            slot.request({"method": "call", "tool": "large", "arguments": {}, "timeout": 2}, lambda: True)
        assert slot.proc is None
        assert slot.request({"method": "call", "tool": "small", "arguments": {}, "timeout": 2},
                            lambda: True) == {"content": [{"type": "text", "text": "xx"}]}
    finally:
        slot.stop()
    for reader in readers:
        reader.join(1)
        assert not reader.is_alive()
