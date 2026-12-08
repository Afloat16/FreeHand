"""The first concurrent sign-ins must all identify the same installation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, BrokenBarrierError, Lock

from freehand.runtime import auth


def test_concurrent_host_identity_creation_returns_the_same_persisted_id(tmp_path, monkeypatch):
    root = tmp_path / "credentials"
    missing = Barrier(2)
    writes = Lock()
    read_text, write_private = Path.read_text, auth.Store._write_private

    def read(file, *args, **kwargs):
        try:
            return read_text(file, *args, **kwargs)
        except FileNotFoundError:
            if file == root / "host_id":
                try:
                    missing.wait(.2)
                except BrokenBarrierError:
                    pass
            raise

    def write(store, path, text):
        # Isolate identity selection from the separate temporary-file naming race.
        with writes:
            return write_private(store, path, text)

    monkeypatch.setattr(Path, "read_text", read)
    monkeypatch.setattr(auth.Store, "_write_private", write)
    with ThreadPoolExecutor(max_workers=2) as pool:
        identities = list(pool.map(lambda _: auth.Store(root).host_id(), range(2)))

    assert identities[0] == identities[1] == (root / "host_id").read_text().strip()
    assert identities[0].startswith("urn:uuid:")
