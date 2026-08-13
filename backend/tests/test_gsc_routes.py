"""Route-level tests for the GSC/Keyword Research routers -- auth guards,
the "not connected yet" 409 path, and /gsc/callback's error-redirect
behavior (which has no auth dependency at all, see
app/core/gsc_oauth_state.py for why). Doesn't exercise real GSC API calls
or Supabase queries beyond the minimal fake needed for these paths --
end-to-end behavior against a real connected account can only be verified
manually with real Google OAuth credentials configured (see the Keyword
Research plan's Manual steps).
"""

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.main import app

_USER_ID = "33333333-3333-3333-3333-333333333333"


class _FakeMaybeSingleQuery:
    def __init__(self, row: dict | None):
        self._row = row

    def eq(self, *_args, **_kwargs):
        return self

    def maybe_single(self):
        return self

    def execute(self):
        return SimpleNamespace(data=self._row)


class _FakeUpsertQuery:
    def execute(self):
        return SimpleNamespace(data=[])


class _FakeTable:
    def __init__(self, name: str, connection_row: dict | None):
        self._name = name
        self._connection_row = connection_row

    def select(self, *_args, **_kwargs):
        # gsc_connections is the only table these tests seed with a real
        # row; anything else (e.g. bing_keyword_cache, now hit
        # unconditionally by /keywords/search) reads back empty -- these
        # tests aren't exercising Bing's cache, just that it doesn't break
        # the GSC auth-guard paths they do care about.
        row = self._connection_row if self._name == "gsc_connections" else None
        return _FakeMaybeSingleQuery(row)

    def upsert(self, *_args, **_kwargs):
        return _FakeUpsertQuery()


class _FakeClient:
    def __init__(self, connection_row: dict | None = None):
        self._connection_row = connection_row

    def table(self, name: str):
        return _FakeTable(name, self._connection_row)


def _client_with(connection_row: dict | None = None) -> TestClient:
    app.dependency_overrides[get_db] = lambda: _FakeClient(connection_row)
    return TestClient(app)


def test_gsc_status_requires_auth():
    client = _client_with()
    try:
        response = client.get("/gsc/status")
        assert response.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_gsc_status_not_connected(make_token):
    client = _client_with(None)
    try:
        token = make_token(sub=_USER_ID)
        response = client.get("/gsc/status", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        assert response.json() == {"connected": False, "selected_property": None, "last_synced_at": None}
    finally:
        app.dependency_overrides.clear()


def test_gsc_status_connected_with_property(make_token):
    row = {"selected_property": "https://example.com/", "last_synced_at": "2026-01-01T00:00:00+00:00"}
    client = _client_with(row)
    try:
        token = make_token(sub=_USER_ID)
        response = client.get("/gsc/status", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        body = response.json()
        assert body["connected"] is True
        assert body["selected_property"] == "https://example.com/"
    finally:
        app.dependency_overrides.clear()


def test_gsc_connect_requires_auth():
    client = _client_with()
    try:
        assert client.get("/gsc/connect").status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_gsc_connect_returns_authorize_url(make_token, monkeypatch):
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test-client-id")
    monkeypatch.setenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8001/gsc/callback")
    from app.core.config import get_settings
    get_settings.cache_clear()
    client = _client_with()
    try:
        token = make_token(sub=_USER_ID)
        response = client.get("/gsc/connect", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        url = response.json()["authorize_url"]
        assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth")
        assert "state=" in url
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()


def test_gsc_callback_missing_code_redirects_with_error():
    client = _client_with()
    try:
        response = client.get("/gsc/callback", params={"state": "whatever"}, follow_redirects=False)
        assert response.status_code in (302, 307)
        assert "gsc=error" in response.headers["location"]
    finally:
        app.dependency_overrides.clear()


def test_gsc_callback_invalid_state_redirects_with_error():
    client = _client_with()
    try:
        response = client.get("/gsc/callback", params={"code": "abc", "state": "not-a-real-state"}, follow_redirects=False)
        assert response.status_code in (302, 307)
        assert "gsc=error" in response.headers["location"]
    finally:
        app.dependency_overrides.clear()


def test_keyword_performance_requires_auth():
    client = _client_with()
    try:
        assert client.get("/keywords/performance").status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_keyword_performance_without_connection_returns_409(make_token):
    client = _client_with(None)
    try:
        token = make_token(sub=_USER_ID)
        response = client.get("/keywords/performance", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_keyword_opportunities_without_property_returns_409(make_token):
    # Connected, but no property selected yet.
    client = _client_with({"id": "conn-1", "selected_property": None})
    try:
        token = make_token(sub=_USER_ID)
        response = client.get("/keywords/opportunities", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_keyword_search_without_connection_returns_unavailable_not_error(make_token):
    # Search degrades gracefully (intent-only) rather than requiring a
    # connection -- unlike performance/opportunities, which are the GSC
    # views themselves and have nothing to show without one.
    client = _client_with(None)
    try:
        token = make_token(sub=_USER_ID)
        response = client.get("/keywords/search", params={"q": "best running shoes"}, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        body = response.json()
        assert body["has_gsc_data"] is False
        assert body["search_volume"] == "Unavailable"
        assert body["search_intent"] == "commercial"
    finally:
        app.dependency_overrides.clear()
