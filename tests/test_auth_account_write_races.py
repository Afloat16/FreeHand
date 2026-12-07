"""Account sign-in changes must not overwrite a concurrently saved service key."""
from concurrent.futures import ThreadPoolExecutor
import threading

import pytest

from fakes import FakeAuth, signed_in_store
from freehand.runtime import auth
from test_auth import browser


@pytest.fixture
def fake_auth(monkeypatch):
    server = FakeAuth()
    monkeypatch.setenv("FREEHAND_AUTH_BASE", server.url)
    try:
        yield server
    finally:
        server.close()


@pytest.mark.parametrize("operation", ["login", "logout"])
def test_account_change_preserves_concurrent_key_update(fake_auth, isolated_home, monkeypatch, operation):
    store = auth.Store()
    entered, release, key_saved = threading.Event(), threading.Event(), threading.Event()
    if operation == "logout":
        signed_in_store(isolated_home)
        original = auth.post_form

        def pause(*args, **kwargs):
            entered.set()
            assert release.wait(3)
            return original(*args, **kwargs)

        monkeypatch.setattr(auth, "post_form", pause)
        change = lambda: auth.logout(store)
    else:
        original = auth._apply_token_response

        def pause(*args, **kwargs):
            original(*args, **kwargs)
            entered.set()
            assert release.wait(3)

        monkeypatch.setattr(auth, "_apply_token_response", pause)
        change = lambda: auth.login(store, port=0, open_browser=browser(fake_auth), notify=lambda _: None)

    def save_key():
        store.set_api_key("TEST_SERVICE_KEY", "offline-test-value")
        key_saved.set()

    with ThreadPoolExecutor(max_workers=2) as pool:
        account = pool.submit(change)
        try:
            assert entered.wait(3)
            key = pool.submit(save_key)
            # Without account locking the key write completes while the old account snapshot is in flight.
            key_saved.wait(.2)
        finally:
            release.set()
        account.result(timeout=3)
        key.result(timeout=3)
    assert store.api_keys() == {"TEST_SERVICE_KEY": "offline-test-value"}
    assert store.has_login() is (operation == "login")
