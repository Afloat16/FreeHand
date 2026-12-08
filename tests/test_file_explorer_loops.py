from test_workbench import client as _client, create, get

client = _client


def test_explorer_skips_cyclic_links_and_keeps_readable_files(client):
    sid = create(client)
    cwd = client.hub.cwd
    (cwd / "report.txt").write_text("keep visible", encoding="utf-8")
    (cwd / "loop").symlink_to("loop")
    (cwd / "first").symlink_to("second")
    (cwd / "second").symlink_to("first")

    status, result = get(client, "files", sid)

    assert status == 200, result
    assert [item["name"] for item in result["items"]] == ["report.txt"]
