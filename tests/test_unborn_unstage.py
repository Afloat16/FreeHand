from test_workbench import client as _client, create, git, post

client = _client


def test_unstage_before_first_commit_preserves_later_edits(client):
    sid = create(client)
    cwd = client.hub.cwd
    git(cwd, "init", "-b", "main")
    path = cwd / "draft.txt"
    path.write_text("staged version", encoding="utf-8")
    git(cwd, "add", "draft.txt")
    path.write_text("newer unstaged work", encoding="utf-8")

    status, result = post(client, "git", sid, action="unstage", paths=["draft.txt"])

    assert status == 200, result
    assert path.read_text(encoding="utf-8") == "newer unstaged work"
    assert not git(cwd, "ls-files")
