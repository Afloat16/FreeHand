"""One interrupted proxy connection must not discard a persistent MCP server's state."""
from pathlib import Path
import socket
import tempfile
import threading
from types import SimpleNamespace

from freehand import mcp
from repl_driver import wait_until


def test_stalled_proxy_request_does_not_terminate_the_persistent_server(monkeypatch):
    class CounterClient:
        calls = 0

        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def call(self, tool, arguments):
            self.calls += 1
            return {"count": self.calls}

    errors = []
    address, ready = [], threading.Event()

    class LocalSocket:
        """Use a real loopback transport so the test also runs where Unix sockets are unavailable."""

        def __init__(self, *args):
            self.connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        def __getattr__(self, name):
            return getattr(self.connection, name)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.connection.close()

        def bind(self, path):
            self.connection.bind(("127.0.0.1", 0))
            address.append(self.connection.getsockname())
            Path(path).touch()

        def listen(self, backlog):
            self.connection.listen(backlog)
            ready.set()

        def connect(self, path):
            self.connection.connect(address[0])

    monkeypatch.setattr(mcp, "socket", SimpleNamespace(socket=LocalSocket, AF_UNIX=1, SOCK_STREAM=1,
                                                      timeout=socket.timeout, SHUT_WR=socket.SHUT_WR))
    monkeypatch.setattr(mcp, "Client", CounterClient)
    monkeypatch.setattr(mcp, "TIMEOUT_S", .05)
    with tempfile.TemporaryDirectory(prefix="mcp-") as directory:
        path = Path(directory) / "s"
        monkeypatch.setattr(mcp, "_socket_path", lambda *args: path)

        def serve():
            try:
                mcp.serve_daemon("counter", {}, idle_s=3)
            except Exception as error:
                errors.append(error)

        worker = threading.Thread(target=serve)
        worker.start()
        try:
            wait_until(lambda: ready.is_set() or errors, what="the MCP proxy socket")
            assert not errors
            payload = {"op": "call", "tool": "count", "arguments": {}}
            assert mcp._sock_call(path, payload, 1)["result"] == {"count": 1}
            with socket.create_connection(address[0], timeout=1) as stalled:
                stalled.sendall(b'{"op":')
                assert stalled.recv(1) == b""
            assert mcp._sock_call(path, payload, 1)["result"] == {"count": 2}
            assert not errors
        finally:
            try:
                mcp._sock_call(path, {"op": "stop"}, 1)
            except OSError:
                pass
            worker.join(5)
        assert not worker.is_alive()
