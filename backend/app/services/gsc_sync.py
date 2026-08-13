"""Keeps app/db `gsc_query_stats` in sync with Google Search Console,
minimizing real API calls (see the module docstring on caching policy
below). Only backs the bulk per-day views (Search Performance, Ranking
Table, Keyword Opportunities) -- a targeted single-keyword lookup
(app/api/routes/keywords.py's `/search`) queries GSC live instead, since
it's a low-frequency, user-initiated, exact-query-filtered call that
doesn't fit the same per-day cache shape (no country dimension is stored
in gsc_query_stats, so mixing a country-filtered live search into the same
cache would silently corrupt it for the un-filtered bulk views).

GSC's Search Analytics data isn't queryable until ~2-3 days after the
fact -- every UI date range is translated to end at `today - GSC_DELAY_DAYS`
*before* it reaches the cache-coverage check below, not just before display.
Without this, "Last 7 days" always looks incomplete (the newest 2-3 days
never have data) and the cache never stabilizes, re-hitting the real API on
every page load. With it, a cached row for any date before the resolved
end date is immutable -- GSC data for a fully-settled day doesn't change
retroactively -- so only the newest day or two ever need a refetch, and
only if the connection's last sync was more than _RESYNC_AFTER old.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any

from supabase import Client

from app.db.queries import get_cached_dates, update_gsc_connection_sync_time, upsert_gsc_query_stats
from app.services import gsc_client
from app.services.gsc_tokens import get_valid_access_token

GSC_DELAY_DAYS = 3
_RESYNC_AFTER = timedelta(hours=12)

_RANGE_DAYS: dict[str, int] = {"7d": 7, "28d": 28, "3m": 90, "6m": 180}


def resolve_date_range(range_key: str) -> tuple[date, date]:
    """Translates a UI range key into the real [start, end] GSC can
    actually answer for right now -- end is never "today", always
    today - GSC_DELAY_DAYS."""
    days = _RANGE_DAYS.get(range_key)
    if days is None:
        raise ValueError(f"Unknown date range: {range_key!r}")
    effective_end = date.today() - timedelta(days=GSC_DELAY_DAYS)
    return effective_end - timedelta(days=days - 1), effective_end


def _needs_sync(cached_dates: set[date], start_date: date, end_date: date, connection: dict[str, Any]) -> bool:
    all_dates = {start_date + timedelta(days=i) for i in range((end_date - start_date).days + 1)}
    if not all_dates.issubset(cached_dates):
        return True
    last_synced_at = connection.get("last_synced_at")
    if not last_synced_at:
        return True
    return datetime.now(timezone.utc) - datetime.fromisoformat(last_synced_at) > _RESYNC_AFTER


async def ensure_fresh_data(db: Client, connection: dict[str, Any], *, start_date: date, end_date: date) -> None:
    property_url = connection.get("selected_property")
    if not property_url:
        return

    cached_dates = get_cached_dates(
        db, connection_id=connection["id"], property=property_url, start_date=start_date, end_date=end_date,
    )
    if not _needs_sync(cached_dates, start_date, end_date, connection):
        return

    access_token = await get_valid_access_token(db, connection)
    rows = await gsc_client.query_search_analytics(
        access_token, property_url, start_date=start_date, end_date=end_date, dimensions=["date", "query", "page"],
    )

    parsed = [
        {
            "connection_id": connection["id"],
            "property": property_url,
            "date": row["keys"][0],
            "query": row["keys"][1],
            "page": row["keys"][2],
            "clicks": row.get("clicks", 0),
            "impressions": row.get("impressions", 0),
            "ctr": row.get("ctr", 0),
            "position": row.get("position", 0),
        }
        for row in rows
    ]
    if parsed:
        upsert_gsc_query_stats(db, rows=parsed)
    update_gsc_connection_sync_time(db, connection_id=connection["id"])
