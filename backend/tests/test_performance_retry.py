import asyncio

import httpx

from app.services.performance import _MAX_RETRIES, _fetch_strategy


def _lighthouse_payload():
    return {
        "lighthouseResult": {
            "categories": {
                "performance": {"score": 0.8},
                "accessibility": {"score": 0.9},
                "best-practices": {"score": 0.85},
                "seo": {"score": 0.95},
            },
            "audits": {},
        }
    }


def test_fetch_strategy_retries_on_429_then_succeeds():
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] < 2:
            return httpx.Response(429, json={"error": "rate limited"})
        return httpx.Response(200, json=_lighthouse_payload())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await _fetch_strategy(
                client, "https://example.com", api_key="key", strategy="mobile", backoff_base=0
            )

    result = asyncio.run(run())
    assert calls["count"] == 2
    assert result["category_scores"]["performance"] == 80.0
    assert "error" not in result


def test_fetch_strategy_gives_up_after_max_retries():
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(503, text="unavailable")

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await _fetch_strategy(
                client, "https://example.com", api_key="key", strategy="desktop", backoff_base=0
            )

    result = asyncio.run(run())
    assert calls["count"] == _MAX_RETRIES + 1
    assert result["error"] is not None
