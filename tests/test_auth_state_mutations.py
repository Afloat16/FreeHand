"""Signing in or out cannot overwrite credentials saved concurrently by another interface."""
from __future__ import annotations

import threading

import pytest

from fakes import FakeAuth, signed_in_store
from freehand.runtime import auth
from test_auth import browser

pytestmark = pytest.mark.skipif(auth.fcntl is None, reason="cross-process credential locking uses flock")


def save_key_while_authentication_is_pending(store, workers, errors):
    done = threading.Event()

    def save():
        try:
            store.set_api_key("NEW_SERVICE_KEY", "test-key")
        except Exception as exc:
            errors.append(exc)
        finally:
            done.set()

    worker = threading.Thread(target=save)
    workers.append(worker)
    worker.start()
    # With serialization the writer waits; without it, its write lands in the authentication operation's gap.
    done.wait(0.25)


def join_writers(workers, errors):
    for worker in workers:
        worker.join(2)
        assert not worker.is_alive()
    assert not errors


def test_logout_preserves_an_api_key_saved_during_revocation(isolated_home, monkeypatch):
    signed_in_store(isolated_home)
    store, workers, errors = auth.Store(), [], []
    monkeypatch.setattr(auth, "get_json", lambda url: {"revocation_endpoint": "https://example.invalid/revoke"})

    def revoke(url, fields, timeout=60):
        save_key_while_authentication_is_pending(store, workers, errors)
        return {}

    monkeypatch.setattr(auth, "post_form", revoke)
    try:
        assert auth.logout(store)
    finally:
        join_writers(workers, errors)
    assert store.api_keys() == {"NEW_SERVICE_KEY": "test-key"}
    assert not store.has_login()


def test_login_preserves_an_api_key_saved_during_the_account_update(monkeypatch):
    server = FakeAuth()
    monkeypatch.setenv("FREEHAND_AUTH_BASE", server.url)
    store, workers, errors = auth.Store(), [], []
    apply = auth._apply_token_response

    def update(account, token):
        apply(account, token)
        save_key_while_authentication_is_pending(store, workers, errors)

    monkeypatch.setattr(auth, "_apply_token_response", update)
    try:
        auth.login(store, port=0, open_browser=browser(server), notify=lambda text: None)
    finally:
        join_writers(workers, errors)
        server.close()
    assert store.api_keys() == {"NEW_SERVICE_KEY": "test-key"}
    assert store.has_login()
