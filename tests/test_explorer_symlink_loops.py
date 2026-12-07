"""A single unresolved directory entry must not hide the working folder's other files."""
import pytest

from test_server import Client
from test_workbench import create, get


@pytest.fixture
def client(tmp_path):
    server = Client(tmp_path / "project")
    try:
        yield server
    finally:
        server.close()


@pytest.mark.parametrize("cycle", [1, 2])
def test_file_explorer_skips_symlink_loops(client, cycle):
    sid = create(client)
    root = client.hub.cwd
    (root / "kept.txt").write_text("still accessible")
    (root / "loop-a").symlink_to("loop-a" if cycle == 1 else "loop-b")
    if cycle == 2:
        (root / "loop-b").symlink_to("loop-a")
    status, result = get(client, "files", sid)
    assert status == 200
    assert [row["name"] for row in result["items"]] == ["kept.txt"]
    assert (root / "loop-a").is_symlink()
