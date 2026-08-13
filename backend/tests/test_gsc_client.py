"""Tests app.services.gsc_client's pagination/filter-building logic against
a fake httpx.AsyncClient -- no real network calls. Follows this test
suite's established pattern of driving async code via asyncio.run() inside
plain sync test functions (see test_worker_pipeline.py) rather than
pytest-asyncio, which isn't configured in this project.
"""

import asyncio
from datetime import date

from app.core.config import get_settings
from app.services import gsc_client


class _FakeResponse:
    def __init__(self, json_data):
        self._json = json_data

    def raise_for_status(self):
        pass

    def json(self):
        return self._json


class _FakeAsyncClient:
    def __init__(self, responses):
        self._responses = list(responses)
        self.requests: list[dict] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, **kwargs):
        self.requests.append({"method": "POST", "url": url, **kwargs})
        return self._responses.pop(0)

    async def get(self, url, **kwargs):
        self.requests.append({"method": "GET", "url": url, **kwargs})
        return self._responses.pop(0)


def test_query_search_analytics_paginates_until_short_page(monkeypatch):
    full_page = [{"keys": [f"q{i}"], "clicks": 1, "impressions": 1, "ctr": 1.0, "position": 1.0} for i in range(2)]
    short_page = [{"keys": ["qlast"], "clicks": 1, "impressions": 1, "ctr": 1.0, "position": 1.0}]
    fake = _FakeAsyncClient([_FakeResponse({"rows": full_page}), _FakeResponse({"rows": short_page})])
    monkeypatch.setattr(gsc_client.httpx, "AsyncClient", lambda **_kwargs: fake)

    rows = asyncio.run(gsc_client.query_search_analytics(
        "token", "https://example.com/", start_date=date(2026, 1, 1), end_date=date(2026, 1, 2),
        dimensions=["query"], row_limit=2,
    ))

    assert len(rows) == 3
    assert len(fake.requests) == 2
    assert fake.requests[0]["json"]["startRow"] == 0
    assert fake.requests[1]["json"]["startRow"] == 2


def test_query_search_analytics_stops_immediately_on_short_first_page(monkeypatch):
    fake = _FakeAsyncClient([_FakeResponse({"rows": [{"keys": ["q1"], "clicks": 1, "impressions": 1, "ctr": 1.0, "position": 1.0}]})])
    monkeypatch.setattr(gsc_client.httpx, "AsyncClient", lambda **_kwargs: fake)

    rows = asyncio.run(gsc_client.query_search_analytics(
        "token", "https://example.com/", start_date=date(2026, 1, 1), end_date=date(2026, 1, 1),
        dimensions=["query"], row_limit=5000,
    ))
    assert len(rows) == 1
    assert len(fake.requests) == 1


def test_query_search_analytics_includes_filters(monkeypatch):
    fake = _FakeAsyncClient([_FakeResponse({"rows": []})])
    monkeypatch.setattr(gsc_client.httpx, "AsyncClient", lambda **_kwargs: fake)

    asyncio.run(gsc_client.query_search_analytics(
        "token", "https://example.com/", start_date=date(2026, 1, 1), end_date=date(2026, 1, 1),
        dimensions=["page"], filters=[{"dimension": "query", "operator": "equals", "expression": "best shoes"}],
    ))

    body = fake.requests[0]["json"]
    assert body["dimensionFilterGroups"] == [{"filters": [{"dimension": "query", "operator": "equals", "expression": "best shoes"}]}]


def test_query_search_analytics_omits_filter_group_when_no_filters(monkeypatch):
    fake = _FakeAsyncClient([_FakeResponse({"rows": []})])
    monkeypatch.setattr(gsc_client.httpx, "AsyncClient", lambda **_kwargs: fake)

    asyncio.run(gsc_client.query_search_analytics(
        "token", "https://example.com/", start_date=date(2026, 1, 1), end_date=date(2026, 1, 1), dimensions=["query"],
    ))
    assert "dimensionFilterGroups" not in fake.requests[0]["json"]


def test_list_sites_handles_missing_site_entry(monkeypatch):
    fake = _FakeAsyncClient([_FakeResponse({})])
    monkeypatch.setattr(gsc_client.httpx, "AsyncClient", lambda **_kwargs: fake)
    sites = asyncio.run(gsc_client.list_sites("token"))
    assert sites == []


def test_list_sites_filters_unverified(monkeypatch):
    entries = [
        {"siteUrl": "https://a.com/", "permissionLevel": "siteOwner"},
        {"siteUrl": "https://b.com/", "permissionLevel": "siteUnverifiedUser"},
    ]
    fake = _FakeAsyncClient([_FakeResponse({"siteEntry": entries})])
    monkeypatch.setattr(gsc_client.httpx, "AsyncClient", lambda **_kwargs: fake)
    sites = asyncio.run(gsc_client.list_sites("token"))
    assert len(sites) == 1
    assert sites[0]["siteUrl"] == "https://a.com/"


def test_build_authorize_url_includes_offline_and_consent(monkeypatch):
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "cid")
    monkeypatch.setenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8001/gsc/callback")
    get_settings.cache_clear()
    try:
        url = gsc_client.build_authorize_url("some-state")
        assert "access_type=offline" in url
        assert "prompt=consent" in url
        assert "state=some-state" in url
        assert "client_id=cid" in url
    finally:
        get_settings.cache_clear()
