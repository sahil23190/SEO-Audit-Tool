"""Real search-volume data for arbitrary keywords via Bing Webmaster
Tools' official GetKeywordStats REST API -- genuinely free, no per-user
OAuth (unlike Google Search Console, this endpoint isn't scoped to any
one verified site; one backend-held API key answers lookups for every
Sanddex user, see app/core/config.py's bing_webmaster_api_key).

This is Bing's own search volume, not Google's -- meaningfully smaller
numbers than Google-scale tools report, since Bing's market share is much
smaller. Presented to the user labeled as such, never conflated with
Google volume.

GetKeywordStats returns WEEKLY impression buckets, not a single "monthly
volume" field -- Bing's API doesn't report one. estimate_monthly_searches
below derives an estimate from the average weekly figure (a real
arithmetic derivation from real data, not an invented number), and always
reports how many weeks of data it's based on so the UI can be transparent
about that. The same weekly buckets also drive a real trend sparkline and
a "search frequency increase" percentage (recent-half vs. earlier-half
average, the same halves-comparison style already used for GSC's
improving/declining opportunity buckets in routes/keywords.py) -- both
genuinely computed from Bing's real data, not estimates of anything Bing
doesn't report. There is still no CPC or competition-score field anywhere
in this API -- those stay "Unavailable" rather than being invented.
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from supabase import Client

from app.core.config import get_settings
from app.db.queries import get_bing_keyword_cache, upsert_bing_keyword_cache

# Bing's own data updates weekly -- no point re-fetching more often than
# that, and this is a *shared* cache (not per-user), so a popular keyword
# only ever costs one real API call per week across every Sanddex user.
_CACHE_TTL = timedelta(days=7)

_BASE_URL = "https://ssl.bing.com/webmaster/api.svc/json/GetKeywordStats"
_WEEKS_PER_MONTH = 4.345

# Bing's country param is 2-letter ISO 3166-1 (lowercase); our UI's country
# selector (shared with the GSC search filter) uses 3-letter codes to match
# GSC's own requirement (see app/services/gsc_client.py's docstring on that).
# This maps between the two rather than expecting the frontend to know both,
# and picks a matching default IETF language tag per country since Bing
# also requires one and our UI's language selector isn't independently
# wired to real values yet (see components/keywords/keyword-search.tsx).
_COUNTRY_TO_BING: dict[str, tuple[str, str]] = {
    "usa": ("us", "en-US"),
    "gbr": ("gb", "en-GB"),
    "can": ("ca", "en-CA"),
    "aus": ("au", "en-AU"),
    "ind": ("in", "en-IN"),
    "deu": ("de", "de-DE"),
    "fra": ("fr", "fr-FR"),
    "esp": ("es", "es-ES"),
    "bra": ("br", "pt-BR"),
    "mex": ("mx", "es-MX"),
    "jpn": ("jp", "ja-JP"),
}
_DEFAULT_COUNTRY = "usa"


def resolve_bing_locale(country_alpha3: str | None) -> tuple[str, str]:
    """Returns (bing_country, bing_language) for our UI's alpha-3 country
    code, defaulting to the US if unset/unrecognized."""
    key = (country_alpha3 or _DEFAULT_COUNTRY).lower()
    return _COUNTRY_TO_BING.get(key, _COUNTRY_TO_BING[_DEFAULT_COUNTRY])


_BING_DATE_RE = re.compile(r"/Date\((\d+)\)/")


def _parse_bing_date(raw: str) -> str | None:
    """Bing's own JSON date format: "/Date(1700000000000)/" (epoch ms)."""
    match = _BING_DATE_RE.match(raw) if raw else None
    if not match:
        return None
    return datetime.fromtimestamp(int(match.group(1)) / 1000, tz=timezone.utc).date().isoformat()


def compute_trend_pct(weekly_series: list[dict[str, Any]]) -> float | None:
    """Recent-half vs. earlier-half average, expressed as a signed percent
    change -- the same halves-comparison approach already used for GSC's
    improving/declining opportunity buckets (routes/keywords.py). Needs at
    least 2 weeks on each side to mean anything."""
    if len(weekly_series) < 4:
        return None
    midpoint = len(weekly_series) // 2
    earlier = [w["impressions"] for w in weekly_series[:midpoint]]
    recent = [w["impressions"] for w in weekly_series[midpoint:]]
    earlier_avg = sum(earlier) / len(earlier)
    if earlier_avg == 0:
        return None
    recent_avg = sum(recent) / len(recent)
    return round((recent_avg - earlier_avg) / earlier_avg * 100, 1)


async def _fetch_live(query: str, country: str, language: str) -> dict[str, Any] | None:
    """Returns {"estimated_monthly_searches": int, "weeks_of_data": int,
    "weekly_series": [{"date": str, "impressions": int}, ...]} or None if
    Bing has no data for this keyword/locale (a real "no data" outcome,
    distinct from an API error) or no API key is configured."""
    settings = get_settings()
    if not settings.bing_webmaster_api_key:
        return None

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            _BASE_URL,
            params={"q": query, "country": country, "language": language, "apikey": settings.bing_webmaster_api_key},
        )
        response.raise_for_status()
        rows = response.json().get("d") or []

    if not rows:
        return None

    weekly_series = [
        {"date": _parse_bing_date(row.get("Date", "")), "impressions": row["Impressions"]}
        for row in rows if "Impressions" in row
    ]
    if not weekly_series:
        return None

    weekly_impressions = [w["impressions"] for w in weekly_series]
    avg_weekly = sum(weekly_impressions) / len(weekly_impressions)
    return {
        "estimated_monthly_searches": round(avg_weekly * _WEEKS_PER_MONTH),
        "weeks_of_data": len(weekly_impressions),
        "weekly_series": weekly_series,
    }


async def get_keyword_volume_cached(db: Client, *, query: str, country: str, language: str) -> dict[str, Any] | None:
    """Cache-first wrapper around _fetch_live -- shared across every
    Sanddex user (keyed by the lookup itself, not by user), see
    bing_keyword_cache's migration comment for why. Result (when not None)
    always includes a "trend_pct" key (float or None), computed fresh from
    the cached weekly_series so it stays correct even for rows written
    before that column existed."""
    if not get_settings().bing_webmaster_api_key:
        # Skip the DB round-trip entirely when the feature isn't configured
        # -- no key means no data regardless of what's cached.
        return None

    normalized = query.strip().lower()
    cached = get_bing_keyword_cache(db, query=normalized, country=country, language=language)
    if cached and datetime.now(timezone.utc) - datetime.fromisoformat(cached["fetched_at"]) < _CACHE_TTL:
        if cached["estimated_monthly_searches"] is None:
            return None
        weekly_series = cached.get("weekly_series") or []
        return {
            "estimated_monthly_searches": cached["estimated_monthly_searches"],
            "weeks_of_data": cached["weeks_of_data"],
            "weekly_series": weekly_series,
            "trend_pct": compute_trend_pct(weekly_series),
        }

    result = await _fetch_live(normalized, country, language)
    upsert_bing_keyword_cache(
        db,
        query=normalized,
        country=country,
        language=language,
        estimated_monthly_searches=result["estimated_monthly_searches"] if result else None,
        weeks_of_data=result["weeks_of_data"] if result else 0,
        weekly_series=result["weekly_series"] if result else None,
    )
    if result is None:
        return None
    return {**result, "trend_pct": compute_trend_pct(result["weekly_series"])}
