"""Stopping the web service must stop both kinds of work owned by a conversation."""
from threading import Event
from types import SimpleNamespace

from freehand import cli, control, inputs, server, session


def running_conversation(tmp_path, monkeypatch):
    directory = session.create(tmp_path, interactive=True)
    conversation = control.Controller(directory, tmp_path)
    conversation.busy = True
    process = SimpleNamespace(returncode=None)
    conversation.shell_proc = [process]
    conversation.shell_cancel = Event()
    stopped = []
    monkeypatch.setattr(inputs, "stop_shell", lambda proc: stopped.append("shell"))
    monkeypatch.setattr(conversation.agent, "cancel", lambda: stopped.append("model"))
    return conversation, stopped


def test_web_shutdown_stops_model_even_when_a_user_shell_is_also_running(tmp_path, monkeypatch):
    httpd, hub = server.make_server(tmp_path)
    conversation, stopped = running_conversation(tmp_path, monkeypatch)
    hub.controllers[conversation.dir.name] = conversation

    def interrupted():
        raise KeyboardInterrupt

    monkeypatch.setattr(server, "make_server", lambda *args: (httpd, hub))
    monkeypatch.setattr(httpd, "serve_forever", interrupted)
    try:
        args = SimpleNamespace(port=0, json=True, no_open=True, daemon=False, background=False)
        assert cli.cmd_web(args) == 0
        assert "shell" in stopped
        assert "model" in stopped
    finally:
        conversation.busy = False
        httpd.server_close()


def test_ordinary_escape_still_stops_the_user_shell_first(tmp_path, monkeypatch):
    conversation, stopped = running_conversation(tmp_path, monkeypatch)
    try:
        conversation.interrupt()
        assert stopped == ["shell"]
    finally:
        conversation.closed = True
