"""Switching services must not save a settings file that the profile reader refuses."""
from __future__ import annotations

import pytest

from freehand import connections, session
from freehand.workbench import WorkbenchError


def profiles(count):
    config = {"provider": "openai-chat", "api_base": "https://service0.example/v1", "auth": "api_key"}
    return {**config, "active_connection": "service0", "connections": {
        f"service{i}": {"name": f"Service {i}", "config": {**config, "api_base": f"https://service{i}.example/v1"}}
        for i in range(count)}}


def test_switch_to_new_service_at_profile_limit_does_not_damage_settings():
    session.write_settings(profiles(100))
    original = session.settings_path().read_bytes()

    with pytest.raises(WorkbenchError, match="At most 100 connections"):
        session.set_default_provider("anthropic")

    assert session.settings_path().read_bytes() == original
    assert len(connections.overview()["items"]) == 100


def test_switch_to_saved_service_still_works_at_profile_limit():
    session.write_settings(profiles(100))

    session.set_default_provider("openai-chat", {"api_base": "https://service99.example/v1", "auth": "api_key"})

    data = session.read_settings()
    assert data["active_connection"] == "service99"
    assert len(data["connections"]) == 100


def test_last_available_profile_slot_can_be_used():
    session.write_settings(profiles(99))

    session.set_default_provider("anthropic")

    data = session.read_settings()
    assert data["provider"] == "anthropic"
    assert len(connections.overview()["items"]) == 100
