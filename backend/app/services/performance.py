"""Core Web Vitals via Google PageSpeed Insights API. Fetches mobile-only
results (Performance/Accessibility/Best Practices/SEO category scores, plus
LCP/CLS/INP/FCP/TBT metrics) for the audited URL. Returns a dict matching
`audit_results.data` for section="performance", with a 0-100 `score`.

Mobile-only is a deliberate choice, not a shortcut: a real PageSpeed
Lighthouse pass commonly takes 15-35s per strategy (measured directly:
desktop 32.5s, mobile 16.5s, for the same URL), and fetching both would by
itself eat most of the audit's time budget. Mobile is what Google's own
mobile-first indexing prioritizes, so it's the one kept.

If no API key is configured, returns a clearly-marked "skipped" result with
a neutral score instead of failing the whole audit. Rate-limited (429) and
transient server (5xx) responses are retried with exponential backoff
before falling back to that same graceful degradation.
"""

import asyncio
from typing import Any

import httpx

_PAGESPEED_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
_CATEGORIES = ["performance", "accessibility", "best-practices", "seo"]
_METRIC_AUDITS = {
    "largest-contentful-paint": "lcp",
    "cumulative-layout-shift": "cls",
    "interactive": "inp",  # Lighthouse doesn't report INP directly; TTI is the closest lab proxy
    "first-contentful-paint": "fcp",
    "total-blocking-time": "tbt",
}
_NEUTRAL_SCORE = 50.0
_MAX_RETRIES = 1  # 2 attempts total -- kept short since the outer deadline below bounds the whole call anyway
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_REQUEST_TIMEOUT = 35.0
# Mobile alone measured at ~16s in isolation, but this call runs concurrent
# with several CPU-bound analysis modules (content/onpage/schema, via
# asyncio.to_thread) inside the same job -- Python's GIL means that CPU
# work can delay how promptly the event loop services this call's socket
# I/O, measured pushing a 16s call past a 25s deadline in practice. This
# margin absorbs that real in-process contention rather than pretending it
# doesn't exist. If the API still doesn't respond in time, this degrades to
# a "skipped" result instead of blowing the budget open-endedly.
_OVERALL_DEADLINE = 35.0


def _parse_strategy_result(payload: dict[str, Any]) -> dict[str, Any]:
    lighthouse = payload.get("lighthouseResult", {})
    categories = lighthouse.get("categories", {})
    audits = lighthouse.get("audits", {})

    category_scores = {
        name: round((categories.get(name, {}).get("score") or 0) * 100, 1) for name in _CATEGORIES
    }
    metrics = {
        short_name: audits.get(audit_id, {}).get("displayValue")
        for audit_id, short_name in _METRIC_AUDITS.items()
    }

    return {"category_scores": category_scores, "metrics": metrics}


async def _fetch_strategy(
    client: httpx.AsyncClient, url: str, *, api_key: str, strategy: str, backoff_base: float = 1.0
) -> dict[str, Any]:
    params_list = [("url", url), ("key", api_key), ("strategy", strategy)] + [
        ("category", c) for c in _CATEGORIES
    ]
    last_error: Exception | None = None

    for attempt in range(_MAX_RETRIES + 1):
        try:
            resp = await client.get(_PAGESPEED_ENDPOINT, params=params_list, timeout=_REQUEST_TIMEOUT)
            if resp.status_code in _RETRYABLE_STATUS and attempt < _MAX_RETRIES:
                await asyncio.sleep(backoff_base * (2**attempt))
                continue
            resp.raise_for_status()
            return _parse_strategy_result(resp.json())
        except httpx.HTTPError as exc:
            last_error = exc
            if attempt < _MAX_RETRIES:
                await asyncio.sleep(backoff_base * (2**attempt))
                continue

    return {"category_scores": {}, "metrics": {}, "error": str(last_error)}


async def fetch_pagespeed(url: str, *, api_key: str, backoff_base: float = 1.0) -> dict[str, Any]:
    if not api_key:
        return {
            "score": _NEUTRAL_SCORE,
            "skipped": True,
            "reason": "GOOGLE_PAGESPEED_API_KEY not configured",
            "desktop": None,
            "mobile": None,
            "issues": ["Performance audit skipped: no PageSpeed API key configured"],
            "passed": [],
        }

    try:
        async with httpx.AsyncClient() as client:
            mobile = await asyncio.wait_for(
                _fetch_strategy(client, url, api_key=api_key, strategy="mobile", backoff_base=backoff_base),
                timeout=_OVERALL_DEADLINE,
            )
    except asyncio.TimeoutError:
        return {
            "score": _NEUTRAL_SCORE,
            "skipped": True,
            "reason": f"PageSpeed did not respond within {_OVERALL_DEADLINE:.0f}s",
            "desktop": None,
            "mobile": None,
            "issues": ["Performance audit skipped: PageSpeed API was too slow to respond"],
            "passed": [],
        }

    scores = list(mobile.get("category_scores", {}).values())
    score = round(sum(scores) / len(scores), 2) if scores else 0.0

    issues: list[str] = []
    if mobile.get("error"):
        issues.append(f"Mobile PageSpeed request failed: {mobile['error']}")
    mobile_perf = mobile.get("category_scores", {}).get("performance")
    if mobile_perf is not None and mobile_perf < 50:
        issues.append("Mobile performance score is poor (<50)")

    return {
        "score": score,
        "skipped": False,
        "reason": None,
        # Desktop is deliberately not fetched -- see module docstring. Kept
        # as an explicit null (not just omitted) so anything reading this
        # section doesn't need a special case for a missing key.
        "desktop": None,
        "mobile": mobile,
        "issues": issues,
        "passed": [] if issues else ["No major performance issues detected"],
    }
