"""A reader that keeps consuming stdout must survive bursts of protocol replies."""
from __future__ import annotations

import json

from test_acp import Peer


def test_reading_client_receives_every_reply_in_a_large_burst():
    peer = Peer()
    try:
        peer.initialize()
        ids = range(1000, 3000)
        payload = b"".join((json.dumps({"jsonrpc": "2.0", "id": rid, "method": "unknown"}) + "\n").encode()
                           for rid in ids)
        peer.proc.stdin.write(payload)
        peer.proc.stdin.flush()
        peer.until(lambda msg: msg.get("id") == 2999)
        replies = [msg["id"] for msg in peer.seen if msg.get("id") in ids]
        assert replies == list(ids)
    finally:
        peer.close()
