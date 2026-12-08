from freehand import session
from freehand.snapshots import Snapshots
from test_workbench import client as _client, create

client = _client


def test_branch_cannot_undo_a_turn_outside_its_conversation(client):
    sid = create(client)
    source = client.hub.controller(sid)
    records = []
    for number, text in enumerate(("first turn", "later turn")):
        before = source.snaps.checkpoint(text)
        path = source.cwd / f"file-{number}.txt"
        path.write_text(text, encoding="utf-8")
        end = source.snaps._commit("after " + text)
        source.snaps.finish(before, end)
        records.append({"items": len(source.agent.items), "commit": before, "text": text, "time": number + 1})
        source.agent.items.append(source.agent.provider.user([{"type": "input_text", "text": text}]))
        source.agent.journal("user", text=text)
    source.agent.save_transcript()
    source.save_messages(records)

    status, result = client.request(f"/api/sessions/{sid}/branch", {"n": 0})

    assert status == 200, result
    branch = client.hub.controller(result["id"])
    assert [entry["commit"] for entry in branch.snaps.entries()] == [records[0]["commit"]]
    assert len(source.snaps.entries()) == 2
    assert (source.cwd / "file-1.txt").read_text(encoding="utf-8") == "later turn"
    status, result = client.request(f"/api/sessions/{branch.dir.name}/undo", {})
    assert status == 200, result
    assert not (source.cwd / "file-0.txt").exists()
    assert (source.cwd / "file-1.txt").read_text(encoding="utf-8") == "later turn"


def test_truncated_session_fork_keeps_only_retained_message_checkpoints(client):
    sid = create(client)
    source = client.hub.controller(sid)
    first = source.snaps.checkpoint("first")
    source.snaps.checkpoint("later")
    kept = [{"commit": first, "items": 0, "text": "first"}]

    fork = session.fork(source.dir, items=[], messages=kept, rewind_users=1)

    assert [entry["commit"] for entry in Snapshots(fork, source.cwd).entries()] == [first]
    assert len(source.snaps.entries()) == 2
