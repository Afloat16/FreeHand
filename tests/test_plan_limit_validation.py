"""A malformed plan-limit field must not break the entire usage panel."""
from __future__ import annotations

import pytest

from freehand import limits


@pytest.mark.parametrize("reply", [
    {"result": [1]},
    {"result": {"rateLimits": "invalid"}},
    {"result": {"rateLimitsByLimitId": [1]}},
    {"error": "unavailable"},
])
def test_malformed_rpc_reply_becomes_an_unavailable_limits_result(monkeypatch, reply):
    monkeypatch.setattr(limits, "find_codex", lambda: "offline-codex")
    monkeypatch.setattr(limits, "_rpc", lambda *args, **kwargs: [{}, reply])

    result = limits.chatgpt()

    assert result["state"] == "error"
    assert "windows" not in result


@pytest.mark.parametrize("percent", [float("inf"), float("nan"), True, 10**400],
                         ids=["infinity", "nan", "boolean", "overflow"])
def test_invalid_percentage_does_not_hide_the_other_limit_window(percent):
    snapshot = {"primary": {"usedPercent": percent},
                "secondary": {"usedPercent": 25, "windowDurationMins": 60, "resetsAt": 1796600000}}

    windows = limits._codex_windows(snapshot)

    assert windows == [{"id": "secondary", "used_percent": 25.0, "minutes": 60, "resets_at": 1796600000.0}]


@pytest.mark.parametrize("invalid", [float("inf"), True, 10**400], ids=["infinity", "boolean", "overflow"])
def test_invalid_optional_numbers_are_omitted_without_losing_the_percentage(invalid):
    windows = limits._codex_windows({"primary": {
        "usedPercent": 5, "windowDurationMins": invalid, "resetsAt": invalid,
    }})

    assert windows == [{"id": "primary", "used_percent": 5.0, "minutes": None, "resets_at": None}]
