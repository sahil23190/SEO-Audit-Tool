"""Tests app.services.bing_keywords -- country/language resolution, the
weekly-impressions -> estimated-monthly-volume derivation, and the
cache-first wrapper. Follows this suite's established pattern of driving
async code via asyncio.run() in plain sync test functions (no
pytest-asyncio configured) and a small fake Supabase client (same shape
as test_gsc_routes.py's) rather than a real database.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.services import bing_keywords


@pytest.fixture
def _with_bing_key(monkeypatch):
    """get_keyword_volume_cached short-circuits to None without even
    touching the DB when no key is configured (see its own docstring) --
    the cache-behavior tests need a key set so that short-circuit doesn't
    mask what they're actually testing."""
    monkeypatch.setenv("BING_WEBMASTER_API_KEY", "test-key")
    from app.core.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_resolve_bing_locale_known_country():
    assert bing_keywords.resolve_bing_locale("gbr") == ("gb", "en-GB")


def test_resolve_bing_locale_case_insensitive():
    assert bing_keywords.resolve_bing_locale("GBR") == ("gb", "en-GB")


def test_resolve_bing_locale_defaults_to_us_when_unset():
    assert bing_keywords.resolve_bing_locale(None) == ("us", "en-US")


def test_resolve_bing_locale_defaults_to_us_when_unknown():
    assert bing_keywords.resolve_bing_locale("xyz") == ("us", "en-US")


class _FakeResponse:
    def __init__(self, json_data):
        self._json = json_data

    def raise_for_status(self):
        pass

    def json(self):
        return self._json


class _FakeAsyncClient:
    def __init__(self, response_json):
        self._response = _FakeResponse(response_json)
        self.requests: list[dict] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url, **kwargs):
        self.requests.append({"url": url, **kwargs})
        return self._response


def test_fetch_live_returns_none_without_api_key(monkeypatch):
    monkeypatch.setenv("BING_WEBMASTER_API_KEY", "")
    from app.core.config import get_settings
    get_settings.cache_clear()
    try:
        result = asyncio.run(bing_keywords._fetch_live("shoes", "us", "en-US"))
        assert result is None
    finally:
        get_settings.cache_clear()


def test_fetch_live_derives_monthly_estimate_from_weekly_average(monkeypatch):
    monkeypatch.setenv("BING_WEBMASTER_API_KEY", "test-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    rows = [
        {"Impressions": 500, "Query": "shoes", "Date": "/Date(1700000000000)/"},
        {"Impressions": 700, "Query": "shoes", "Date": "/Date(1700604800000)/"},
    ]
    fake = _FakeAsyncClient({"d": rows})
    monkeypatch.setattr(bing_keywords.httpx, "AsyncClient", lambda **_kwargs: fake)

    try:
        result = asyncio.run(bing_keywords._fetch_live("shoes", "us", "en-US"))
        assert result is not None
        assert result["weeks_of_data"] == 2
        # avg weekly = 600, * 4.345 weeks/month = 2607
        assert result["estimated_monthly_searches"] == round(600 * 4.345)
        assert fake.requests[0]["params"]["apikey"] == "test-key"
        assert result["weekly_series"] == [
            {"date": "2023-11-14", "impressions": 500},
            {"date": "2023-11-21", "impressions": 700},
        ]
    finally:
        get_settings.cache_clear()


def test_parse_bing_date_handles_missing_or_malformed():
    assert bing_keywords._parse_bing_date("") is None
    assert bing_keywords._parse_bing_date("not-a-date") is None


def test_compute_trend_pct_needs_at_least_four_weeks():
    weekly = [{"impressions": i} for i in [10, 20, 30]]
    assert bing_keywords.compute_trend_pct(weekly) is None


def test_compute_trend_pct_positive_and_negative():
    rising = [{"impressions": v} for v in [100, 100, 200, 200]]
    assert bing_keywords.compute_trend_pct(rising) == 100.0

    falling = [{"impressions": v} for v in [200, 200, 100, 100]]
    assert bing_keywords.compute_trend_pct(falling) == -50.0


def test_compute_trend_pct_zero_baseline_is_none():
    weekly = [{"impressions": v} for v in [0, 0, 10, 10]]
    assert bing_keywords.compute_trend_pct(weekly) is None


def test_fetch_live_returns_none_when_bing_has_no_data(monkeypatch):
    monkeypatch.setenv("BING_WEBMASTER_API_KEY", "test-key")
    from app.core.config import get_settings
    get_settings.cache_clear()

    fake = _FakeAsyncClient({"d": []})
    monkeypatch.setattr(bing_keywords.httpx, "AsyncClient", lambda **_kwargs: fake)

    try:
        result = asyncio.run(bing_keywords._fetch_live("a-very-obscure-term", "us", "en-US"))
        assert result is None
    finally:
        get_settings.cache_clear()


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


def test_get_keyword_volume_cached_skips_db_entirely_without_api_key(monkeypatch):
    monkeypatch.setenv("BING_WEBMASTER_API_KEY", "")
    from app.core.config import get_settings
    get_settings.cache_clear()

    class _BoomDb:
        def table(self, _name):
            raise AssertionError("should never touch the DB when no API key is configured")

    try:
        result = asyncio.run(bing_keywords.get_keyword_volume_cached(_BoomDb(), query="shoes", country="us", language="en-US"))
        assert result is None
    finally:
        get_settings.cache_clear()


def test_get_keyword_volume_cached_uses_fresh_cache_without_live_call(monkeypatch, _with_bing_key):
    fresh = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    weekly_series = [{"impressions": v} for v in [100, 100, 200, 200]]
    db = _FakeDb(cached_row={
        "estimated_monthly_searches": 1234, "weeks_of_data": 8, "fetched_at": fresh, "weekly_series": weekly_series,
    })

    async def _boom(*_args, **_kwargs):
        raise AssertionError("should not hit the live API when cache is fresh")
    monkeypatch.setattr(bing_keywords, "_fetch_live", _boom)

    result = asyncio.run(bing_keywords.get_keyword_volume_cached(db, query="shoes", country="us", language="en-US"))
    assert result == {
        "estimated_monthly_searches": 1234, "weeks_of_data": 8, "weekly_series": weekly_series, "trend_pct": 100.0,
    }


def test_get_keyword_volume_cached_refetches_when_stale(monkeypatch, _with_bing_key):
    stale = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    db = _FakeDb(cached_row={"estimated_monthly_searches": 1234, "weeks_of_data": 8, "fetched_at": stale, "weekly_series": []})

    async def _fresh(*_args, **_kwargs):
        return {"estimated_monthly_searches": 9999, "weeks_of_data": 4, "weekly_series": []}
    monkeypatch.setattr(bing_keywords, "_fetch_live", _fresh)

    result = asyncio.run(bing_keywords.get_keyword_volume_cached(db, query="shoes", country="us", language="en-US"))
    assert result == {"estimated_monthly_searches": 9999, "weeks_of_data": 4, "weekly_series": [], "trend_pct": None}
    assert len(db.upserts) == 1
    assert db.upserts[0]["estimated_monthly_searches"] == 9999


def test_get_keyword_volume_cached_persists_none_result(monkeypatch, _with_bing_key):
    db = _FakeDb(cached_row=None)

    async def _no_data(*_args, **_kwargs):
        return None
    monkeypatch.setattr(bing_keywords, "_fetch_live", _no_data)

    result = asyncio.run(bing_keywords.get_keyword_volume_cached(db, query="asdkjaskjd", country="us", language="en-US"))
    assert result is None
    assert db.upserts[0]["estimated_monthly_searches"] is None
