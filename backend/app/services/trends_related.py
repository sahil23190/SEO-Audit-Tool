"""Related-keyword suggestions for an arbitrary seed keyword (e.g. "shoes"
-> "how to choose running shoes", "nike vomero plus", ...), sourced from a
self-hosted wrapper around Google Trends (see trends_api_base_url in
app/core/config.py). This is NOT Google's official Trends API alpha --
that program is application-gated with almost no public access. The
wrapper instead scrapes trends.google.com directly, which means it has no
uptime/quota guarantee and can be rate-limited by Google at any moment
(confirmed live during development: two consecutive calls both returned
429). Treated as a best-effort *supplement* to GSC-derived related
keywords (app/api/routes/keywords.py), never the only source -- when it's
unavailable, related keywords simply falls back to whatever GSC has,
rather than surfacing an error.
"""

from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from supabase import Client

from app.core.config import get_settings
from app.db.queries import get_trends_related_cache, upsert_trends_related_cache

# Trends data doesn't change hour to hour, and the upstream is fragile --
# caching aggressively both reduces load on it and smooths over rate-limit
# blips for keywords other users have already searched recently.
_CACHE_TTL = timedelta(hours=24)
_TIMEOUT = 10.0


async def _fetch_live(keyword: str) -> dict[str, Any] | None:
    """Returns {"top_queries": [...], "rising_queries": [...]} or None if
    the feature is unconfigured, the upstream errored, or it's currently
    rate-limited -- all treated the same way by the caller (degrade
    quietly, don't surface as an error)."""
    settings = get_settings()
    if not settings.trends_api_base_url:
        return None

    url = f"{settings.trends_api_base_url.rstrip('/')}/related-queries"
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            response = await client.get(url, params={"keyword": keyword})
    except httpx.HTTPError:
        return None

    if response.status_code != 200:
        # Most commonly 429 (Google rate-limited the scrape) or 502
        # (upstream Google Trends error) -- neither is actionable here.
        return None

    data = response.json()
    return {
        "top_queries": [{"query": q["query"], "value": q["value"]} for q in data.get("top_queries", [])],
        "rising_queries": [{"query": q["query"], "value": q["value"]} for q in data.get("rising_queries", [])],
    }


async def get_related_queries_cached(db: Client, *, keyword: str) -> dict[str, Any] | None:
    """Cache-first wrapper around _fetch_live -- shared across every
    Sanddex user (keyed by keyword only), see trends_related_cache's
    migration comment for why. A failed live fetch is never cached, so a
    transient rate-limit doesn't suppress retries for the full TTL."""
    if not get_settings().trends_api_base_url:
        return None

    normalized = keyword.strip().lower()
    cached = get_trends_related_cache(db, keyword=normalized)
    if cached and datetime.now(timezone.utc) - datetime.fromisoformat(cached["fetched_at"]) < _CACHE_TTL:
        return {"top_queries": cached["top_queries"] or [], "rising_queries": cached["rising_queries"] or []}

    result = await _fetch_live(normalized)
    if result is None:
        return None
    upsert_trends_related_cache(
        db, keyword=normalized, top_queries=result["top_queries"], rising_queries=result["rising_queries"],
    )
    return result
