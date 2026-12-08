import json

import pytest

from freehand import session
from freehand.runtime import auth


@pytest.mark.parametrize("value", [["old-model"], "old-model", 123])
def test_bad_model_cache_does_not_block_new_sessions_or_refresh(tmp_path, monkeypatch, value):
    auth.home().mkdir(parents=True)
    path = auth.home() / "models.json"
    path.write_text(json.dumps({"models": value, "fetched": 0}), encoding="utf-8")

    assert session.models_stale() is True
    config = session.new_config(tmp_path, interactive=True)
    assert config["model"]
    monkeypatch.setattr(auth, "get_json", lambda *args, **kwargs: {"data": [{"id": "fresh-model"}]})
    found = session.refresh_models("test", "https://example.invalid")
    assert found[0]["slug"] == "fresh-model"
    assert set(session.models_cache()["models"]) == {"fresh-model"}


def test_valid_model_cache_metadata_is_preserved():
    auth.home().mkdir(parents=True)
    path = auth.home() / "models.json"
    data = {"models": {"custom": {"context_window": 12345}}, "fetched": 123.5,
            "efforts": {"custom": ["low", "high"]}}
    path.write_text(json.dumps(data), encoding="utf-8")
    assert session.models_cache() == data


@pytest.mark.parametrize("fetched", ["yesterday", [], float("nan"), float("inf")])
def test_invalid_cache_age_requests_a_refresh(fetched):
    auth.home().mkdir(parents=True)
    (auth.home() / "models.json").write_text(json.dumps({"models": {}, "fetched": fetched}), encoding="utf-8")
    assert session.models_stale() is True
