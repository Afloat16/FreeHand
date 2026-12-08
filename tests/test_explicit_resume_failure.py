from types import SimpleNamespace

import pytest

from freehand import cli, session, ui


@pytest.mark.parametrize("ambiguous", [False, True])
def test_explicit_bad_resume_does_not_start_a_new_conversation(tmp_path, monkeypatch, ambiguous):
    session.set_trust(tmp_path, True)
    prefix = "missing"
    if ambiguous:
        session.create(tmp_path, interactive=True)
        prefix = session.create(tmp_path, interactive=True).name[:8]
    before = set(session.sessions_dir().glob("*"))
    opened = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr(ui, "Interactive", lambda directory, *args, **kwargs:
                        opened.append(directory) or SimpleNamespace(run=lambda: 99))

    assert cli.main(["--resume", prefix]) == 2
    assert opened == []
    assert set(session.sessions_dir().glob("*")) == before


@pytest.mark.parametrize("flag", ["--resume", "--continue"])
def test_resume_without_an_id_can_still_start_a_new_conversation(tmp_path, monkeypatch, flag):
    session.set_trust(tmp_path, True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr(ui, "Interactive", lambda *args, **kwargs: SimpleNamespace(run=lambda: 99))

    assert cli.main([flag]) == 99
    assert len(list(session.sessions_dir().glob("*"))) == 1
