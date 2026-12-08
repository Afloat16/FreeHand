"""One malformed optional catalog URL must not discard every provider's model data."""
from __future__ import annotations

import pytest

from freehand import modelmetadata, session
from freehand.runtime import auth


@pytest.mark.parametrize("url", ["https://[broken", "https://[::1", "https://host：443"])
def test_bad_provider_url_does_not_abort_catalog_sync(monkeypatch, url):
    catalog = {"bad": {"api": url, "models": {"broken-address-model": {"reasoning_options": [{"type": "toggle"}]}}},
               "good": {"api": "https://valid.example/v1", "models": {"working-model": {
                   "limit": {"context": 1000, "output": 100}, "reasoning_options": [{"type": "toggle"}]}}}}
    monkeypatch.setattr(auth, "get_json", lambda *args, **kwargs: catalog)
    assert session.sync_catalog() == 1
    assert session.model_metadata("working-model")["context_window"] == 1000
    assert session.models_cache()["efforts"] == {"valid.example": {"working-model": "none high"}}


@pytest.mark.parametrize("url", ["https://[broken", "https://[::1", "https://host：443"])
def test_malformed_connection_address_has_no_catalog_effort_match(url):
    assert modelmetadata.efforts([{"valid.example": {"working-model": "high"}}], url, "working-model") is None
