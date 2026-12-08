import pytest

from freehand import workbench_state
from test_no_project import record
from test_workbench import client as _client, create, get

client = _client


@pytest.mark.parametrize("saved", ["broken JSON", "[]", "null", "42"])
def test_bad_seen_preference_does_not_hide_usage_or_activity(client, saved):
    sid = create(client)
    record(client.hub.controller(sid).dir, "a real conversation", 1)
    workbench_state.patch({"freehand.seen": saved})

    for action in ("usage", "tasks"):
        status, result = get(client, action)
        assert status == 200, result
        row = next(row for row in result["items"] if row["id"] == sid)
        assert row["seen"] == 0
