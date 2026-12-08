import pytest

from test_workbench import client as _client, create, get

client = _client


@pytest.mark.parametrize("extension, separator", [("csv", ","), ("tsv", "\t")])
def test_both_csv_previews_accept_large_cells_within_file_limit(client, extension, separator):
    sid = create(client)
    cell = "x" * 150_000
    path = client.hub.cwd / f"report.{extension}"
    path.write_text(f"name{separator}value\nrecord{separator}{cell}\n", encoding="utf-8")
    routes = [get(client, "csv", sid, path=path.name),
              client.request(f"/api/sessions/{sid}/file-preview?path={path.name}")]
    for status, result in routes:
        assert status == 200, result
        assert result["rows"] == [["name", "value"], ["record", cell]]


def test_large_csv_file_limit_still_applies(client):
    sid = create(client)
    (client.hub.cwd / "large.csv").write_text("x" * 2_000_001, encoding="utf-8")
    assert get(client, "csv", sid, path="large.csv")[0] == 400
    assert client.request(f"/api/sessions/{sid}/file-preview?path=large.csv")[0] == 413
