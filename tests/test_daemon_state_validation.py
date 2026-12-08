"""Invalid saved state and unrelated HTTP responses must be treated as unavailable."""
from __future__ import annotations

import json

import pytest

from freehand import daemon


@pytest.mark.parametrize("key", ["url", "token"])
@pytest.mark.parametrize("value", [42, True, ["value"], {"value": "present"}])
def test_non_string_state_fields_are_not_reused(key, value):
    state = {"url": "http://127.0.0.1:1/?token=test", "token": "test", key: value}
    path = daemon.state_path()
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(state))
    assert daemon.read_state() is None


@pytest.mark.parametrize("reply", [[], ["unrelated"], "not a server", 1, True])
def test_ping_ignores_json_that_is_not_an_object(monkeypatch, reply):
    monkeypatch.setattr(daemon, "_call", lambda *args: reply)
    assert daemon.ping({}) is None


def test_valid_server_state_and_ping_are_retained(monkeypatch):
    state = {"url": "http://127.0.0.1:1/?token=test", "token": "test"}
    path = daemon.state_path()
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(state))
    assert daemon.read_state() == state
    monkeypatch.setattr(daemon, "_call", lambda *args: {"build": "current", "busy": True})
    assert daemon.ping(state) == {"build": "current", "busy": True}
