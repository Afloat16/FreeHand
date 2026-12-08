import test_workbench
from freehand import cli, session, workbench
from freehand.runtime import auth

client = test_workbench.client


def test_trash_keeps_colliding_sessions_at_the_top_level(monkeypatch):
    monkeypatch.setattr(session.time, "time", lambda: 1234567890)
    original = session.sessions_dir() / "same-session"
    trash = auth.home() / "trash"
    for name in (original.name, original.name + "-1234567890"):
        older = trash / name
        older.mkdir(parents=True)
        (older / "session.json").write_text('{"title":"older"}', encoding="utf-8")
    original.mkdir(parents=True)
    (original / "session.json").write_text('{"title":"newer"}', encoding="utf-8")

    moved = session.trash(original)

    assert moved.parent == trash
    assert '"newer"' in (moved / "session.json").read_text(encoding="utf-8")
    assert session.info(moved)["title"] == "newer"
    assert all(not (path / original.name).exists() for path in trash.iterdir())
    assert len(list(trash.iterdir())) == 3


def test_gc_keeps_trace_for_a_renamed_trash_collision():
    original = session.create(None, interactive=True)
    trace = auth.home() / "trace" / original.name
    trace.mkdir(parents=True)
    trash = auth.home() / "trash" / original.name
    trash.mkdir(parents=True)
    moved = session.trash(original)
    trash.rmdir()
    assert moved != trash
    assert cli.main(["gc"]) == 0
    assert trace.is_dir()


def test_web_delete_keeps_colliding_sessions_recoverable(client, monkeypatch):
    monkeypatch.setattr(session.time, "time", lambda: 1234567890)
    sid = test_workbench.create(client)
    session.set_title(client.hub.controller(sid).dir, "newer")
    trash = auth.home() / "trash"
    for name in (sid, sid + "-1234567890"):
        older = trash / name
        older.mkdir(parents=True)
        (older / "session.json").write_text('{"title":"older"}', encoding="utf-8")

    status, result = client.request(f"/api/sessions/{sid}/delete", {})

    assert status == 200, result
    assert sorted(row["title"] for row in workbench.all_records(trash=True)) == ["newer", "older", "older"]
