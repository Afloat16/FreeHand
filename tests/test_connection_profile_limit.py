"""CLI provider switches obey the same profile capacity as the connection editor."""
from __future__ import annotations

import pytest

from freehand import session
from freehand.runtime import providers
from freehand.workbench import WorkbenchError


def full_settings():
    profiles = {f"profile-{n}": {"name": f"Connection {n}", "config": {
        "provider": providers.RESPONSES, "api_base": f"https://service-{n}.example/v1", "model": f"model-{n}"}}
                for n in range(100)}
    return {**profiles["profile-0"]["config"], "connections": profiles, "active_connection": "profile-0"}


def test_new_provider_at_capacity_does_not_make_settings_unreadable():
    before = full_settings()
    session.write_settings(before)
    with pytest.raises(WorkbenchError, match="100 connections"):
        session.set_default_provider(providers.ANTHROPIC)
    assert session.read_settings() == before


def test_existing_provider_can_still_be_selected_at_capacity():
    before = full_settings()
    session.write_settings(before)
    session.set_default_provider(providers.RESPONSES, {"api_base": "https://service-99.example/v1"})
    after = session.read_settings()
    assert len(after["connections"]) == 100
    assert after["active_connection"] == "profile-99"
    assert after["model"] == "model-99"
