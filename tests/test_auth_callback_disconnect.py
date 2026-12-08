"""The browser's acknowledgement page is not part of completing the OAuth callback."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from freehand.runtime import auth


def disconnected(status, text):
    raise BrokenPipeError("the browser closed the callback page")


@pytest.mark.parametrize("query,expected", [
    ("state=pending&code=test-code", {"state": "pending", "code": "test-code"}),
    ("state=pending&error=access_denied", {"state": "pending", "error": "access_denied"}),
    ("state=pending", {"error": "missing_code"}),
])
def test_validated_callback_completes_even_if_the_browser_disconnects(query, expected):
    callback = auth._Callback("pending", 0)
    try:
        handler = SimpleNamespace(path=f"{auth.CALLBACK_PATH}?{query}", _page=disconnected)
        with pytest.raises(BrokenPipeError):
            callback.server.RequestHandlerClass.do_GET(handler)
        assert callback.done.is_set()
        assert callback.result == expected
    finally:
        callback.close()


def test_disconnected_wrong_state_does_not_complete_the_pending_sign_in():
    callback = auth._Callback("pending", 0)
    try:
        handler = SimpleNamespace(path=f"{auth.CALLBACK_PATH}?state=wrong&code=test-code", _page=disconnected)
        with pytest.raises(BrokenPipeError):
            callback.server.RequestHandlerClass.do_GET(handler)
        assert not callback.done.is_set()
        assert callback.result == {}
    finally:
        callback.close()
