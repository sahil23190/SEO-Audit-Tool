"""Tests app.services.trends_related -- the cache-first wrapper around a
self-hosted, unofficial Google Trends scraper. Follows this suite's
established pattern (see test_bing_keywords.py) of driving async code via
asyncio.run() in plain sync test functions and small fake httpx/Supabase
clients rather than real network/database calls.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.services import trends_related


@pytest.fixture
def _with_trends_url(monkeypatch):
    """get_related_queries_cached short-circuits to None without touching
    the DB when unconfigured -- cache-behavior tests need a base URL set
    so that short-circuit doesn't mask what they're actually testing."""
    monkeypatch.setenv("TRENDS_API_BASE_URL", "https://example-trends.test")
    from app.core.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


class _FakeResponse:
    def __init__(self, status_code: int, json_data: dict | None = None):
        self.status_code = status_code
        self._json = json_data or {}

    def json(self):
        return self._json


class _FakeAsyncClient:
    def __init__(self, response: _FakeResponse):
        self._response = response
        self.requests: list[dict] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url, **kwargs):
        self.requests.append({"url": url, **kwargs})
        return self._response


def test_fetch_live_returns_none_without_base_url(monkeypatch):
    monkeypatch.setenv("TRENDS_API_BASE_URL", "")
    from app.core.config import get_settings
    get_settings.cache_clear()
    try:
        result = asyncio.run(trends_related._fetch_live("shoes"))
        assert result is None
    finally:
        get_settings.cache_clear()


def test_fetch_live_parses_top_and_rising_queries(monkeypatch, _with_trends_url):
    payload = {
        "keyword": "shoes",
        "top_queries": [{"query": "nike shoes", "value": 100}],
        "rising_queries": [{"query": "best running shoes 2025", "value": "+1,000%"}],
    }
    fake = _FakeAsyncClient(_FakeResponse(200, payload))
    monkeypatch.setattr(trends_related.httpx, "AsyncClient", lambda **_kwargs: fake)

    result = asyncio.run(trends_related._fetch_live("shoes"))
    assert result == {
        "top_queries": [{"query": "nike shoes", "value": 100}],
        "rising_queries": [{"query": "best running shoes 2025", "value": "+1,000%"}],
    }
    assert fake.requests[0]["params"] == {"keyword": "shoes"}


def test_fetch_live_returns_none_on_rate_limit(monkeypatch, _with_trends_url):
    fake = _FakeAsyncClient(_FakeResponse(429, {"detail": "Google Trends rate limit exceeded."}))
    monkeypatch.setattr(trends_related.httpx, "AsyncClient", lambda **_kwargs: fake)

    result = asyncio.run(trends_related._fetch_live("shoes"))
    assert result is None


def test_fetch_live_returns_none_on_network_error(monkeypatch, _with_trends_url):
    import httpx

    class _BoomClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, *_args, **_kwargs):
            raise httpx.ConnectTimeout("timed out")

    monkeypatch.setattr(trends_related.httpx, "AsyncClient", lambda **_kwargs: _BoomClient())
    result = asyncio.run(trends_related._fetch_live("shoes"))
    assert result is None


class _FakeCacheQuery:
    def __init__(self, row: dict | None):
        self._row = row

    def eq(self, *_args, **_kwargs):
        return self

    def maybe_single(self):
        return self

    def execute(self):
        return SimpleNamespace(data=self._row)


class _FakeUpsertQuery:
    def __init__(self, recorder: list[dict], payload: dict):
        recorder.append(payload)

    def execute(self):
        return SimpleNamespace(data=[])


class _FakeCacheTable:
    def __init__(self, client, row: dict | None):
        self.client = client
        self._row = row

    def select(self, *_args, **_kwargs):
        return _FakeCacheQuery(self._row)

    def upsert(self, payload, **_kwargs):
        return _FakeUpsertQuery(self.client.upserts, payload)


class _FakeDb:
    def __init__(self, cached_row: dict | None = None):
        self._cached_row = cached_row
        self.upserts: list[dict] = []

    def table(self, _name: str):
        return _FakeCacheTable(self, self._cached_row)


def test_get_related_queries_cached_skips_db_entirely_without_base_url(monkeypatch):
    monkeypatch.setenv("TRENDS_API_BASE_URL", "")
    from app.core.config import get_settings
    get_settings.cache_clear()

    class _BoomDb:
        def table(self, _name):
            raise AssertionError("should never touch the DB when no base URL is configured")

    try:
        result = asyncio.run(trends_related.get_related_queries_cached(_BoomDb(), keyword="shoes"))
        assert result is None
    finally:
        get_settings.cache_clear()


def test_get_related_queries_cached_uses_fresh_cache_without_live_call(monkeypatch, _with_trends_url):
    fresh = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    db = _FakeDb(cached_row={
        "top_queries": [{"query": "nike shoes", "value": 100}],
        "rising_queries": [],
        "fetched_at": fresh,
    })

    async def _boom(*_args, **_kwargs):
        raise AssertionError("should not hit the live API when cache is fresh")
    monkeypatch.setattr(trends_related, "_fetch_live", _boom)

    result = asyncio.run(trends_related.get_related_queries_cached(db, keyword="shoes"))
    assert result == {"top_queries": [{"query": "nike shoes", "value": 100}], "rising_queries": []}


def test_get_related_queries_cached_refetches_when_stale(monkeypatch, _with_trends_url):
    stale = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
    db = _FakeDb(cached_row={"top_queries": [], "rising_queries": [], "fetched_at": stale})

    async def _fresh(*_args, **_kwargs):
        return {"top_queries": [{"query": "new shoes", "value": 50}], "rising_queries": []}
    monkeypatch.setattr(trends_related, "_fetch_live", _fresh)

    result = asyncio.run(trends_related.get_related_queries_cached(db, keyword="shoes"))
    assert result == {"top_queries": [{"query": "new shoes", "value": 50}], "rising_queries": []}
    assert len(db.upserts) == 1


def test_get_related_queries_cached_does_not_cache_failures(monkeypatch, _with_trends_url):
    db = _FakeDb(cached_row=None)

    async def _rate_limited(*_args, **_kwargs):
        return None
    monkeypatch.setattr(trends_related, "_fetch_live", _rate_limited)

    result = asyncio.run(trends_related.get_related_queries_cached(db, keyword="shoes"))
    assert result is None
    assert db.upserts == []
