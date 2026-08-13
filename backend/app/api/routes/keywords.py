"""Keyword Research endpoints. Search Performance/Ranking Table/Keyword
Opportunities are backed by the user's own Google Search Console data
(real, free, official). Search Volume for the arbitrary-keyword search box
comes from Bing Webmaster Tools' GetKeywordStats (real, free, official,
not scoped to any user's site -- see app/services/bing_keywords.py) when
BING_WEBMASTER_API_KEY is configured, else "Unavailable" -- the source
isn't named in user-facing text (see _bing_search_volume below), only in
these internal comments. Search Intent is plain rule-based text analysis.
There is no free, official source for CPC or a competition/difficulty
score, so neither field exists on the response model at all. Related
Keywords combines the user's real GSC query history with best-effort
suggestions from a self-hosted, unofficial Google Trends scraper (see
app/services/trends_related.py) when TRENDS_API_BASE_URL is configured --
the latter can silently return nothing if that upstream is rate-limited."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import Client

from app.api.deps import get_db
from app.core.security import get_current_user_id_required
from app.db.queries import get_gsc_connection, get_gsc_query_stats
from app.models.gsc import (
    KeywordOpportunitiesOut, KeywordOverviewOut, KeywordPerformanceOut, OpportunityItemOut,
    RankingRowOut, RelatedKeywordOut, RelatedKeywordsOut, SearchTrendPointOut,
)
from app.services import bing_keywords, gsc_client, trends_related
from app.services.gsc_sync import ensure_fresh_data, resolve_date_range
from app.services.gsc_tokens import get_valid_access_token
from app.services.keyword_intent import classify_intent

router = APIRouter(prefix="/keywords", tags=["keywords"])

_VALID_RANGES = {"7d", "28d", "3m", "6m"}
_SEARCH_LOOKBACK_RANGE = "3m"
_RELATED_KEYWORD_LIMIT = 20
# Reserved independently so rising queries can't get crowded out entirely
# by a long top_queries list (Trends often returns 20+ top queries, which
# would otherwise fill the whole _RELATED_KEYWORD_LIMIT before rising
# queries are ever appended).
_TRENDS_TOP_LIMIT = 12
_TRENDS_RISING_LIMIT = 8
_STOPWORDS = {"the", "a", "an", "of", "for", "and", "or", "to", "in", "on", "with"}


def _require_property(db: Client, user_id: str) -> dict:
    connection = get_gsc_connection(db, user_id=user_id)
    if not connection or not connection.get("selected_property"):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Connect Google Search Console and select a property to see this data.",
        )
    return connection


def _aggregate_by_query(stats: list[dict]) -> list[RankingRowOut]:
    by_query: dict[str, dict] = {}
    for row in stats:
        agg = by_query.setdefault(row["query"], {"clicks": 0, "impressions": 0, "pos_weighted": 0.0, "pages": {}})
        clicks, impressions = row["clicks"], row["impressions"]
        agg["clicks"] += clicks
        agg["impressions"] += impressions
        # GSC's own "position" is itself an impression-weighted average --
        # rolling several rows back up the same way keeps that meaning.
        agg["pos_weighted"] += row["position"] * max(impressions, 1)
        agg["pages"][row["page"]] = agg["pages"].get(row["page"], 0) + clicks

    rows = []
    for query, agg in by_query.items():
        weight = sum(max(0, v) for v in [agg["impressions"]]) or 1
        top_page = max(agg["pages"].items(), key=lambda kv: kv[1])[0] if agg["pages"] else ""
        rows.append(RankingRowOut(
            query=query,
            position=round(agg["pos_weighted"] / weight, 2),
            clicks=agg["clicks"],
            impressions=agg["impressions"],
            ctr=round(agg["clicks"] / agg["impressions"], 4) if agg["impressions"] else 0.0,
            page=top_page,
        ))
    return sorted(rows, key=lambda r: r.impressions, reverse=True)


@router.get("/performance", response_model=KeywordPerformanceOut)
async def get_performance(
    range: str = Query("28d"), user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db),
) -> KeywordPerformanceOut:
    if range not in _VALID_RANGES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"range must be one of {sorted(_VALID_RANGES)}")
    connection = _require_property(db, user_id)
    start_date, end_date = resolve_date_range(range)
    await ensure_fresh_data(db, connection, start_date=start_date, end_date=end_date)

    stats = get_gsc_query_stats(
        db, connection_id=connection["id"], property=connection["selected_property"], start_date=start_date, end_date=end_date,
    )
    rows = _aggregate_by_query(stats)
    total_clicks = sum(r.clicks for r in rows)
    total_impressions = sum(r.impressions for r in rows)
    weight = sum(s["impressions"] for s in stats) or 1
    avg_position = sum(s["position"] * s["impressions"] for s in stats) / weight if stats else None

    return KeywordPerformanceOut(
        range=range,
        data_current_through=end_date,
        total_clicks=total_clicks,
        total_impressions=total_impressions,
        avg_ctr=round(total_clicks / total_impressions, 4) if total_impressions else 0.0,
        avg_position=round(avg_position, 2) if avg_position is not None else None,
        rows=rows,
    )


class _BingVolume:
    def __init__(self, search_volume: str, trend: list[SearchTrendPointOut], frequency_change_pct: float | None):
        self.search_volume = search_volume
        self.trend = trend
        self.frequency_change_pct = frequency_change_pct


async def _bing_search_volume(db: Client, q: str, country: str | None) -> _BingVolume:
    bing_country, bing_language = bing_keywords.resolve_bing_locale(country)
    result = await bing_keywords.get_keyword_volume_cached(db, query=q, country=bing_country, language=bing_language)
    if result is None:
        return _BingVolume("Unavailable", [], None)
    weeks = result["weeks_of_data"]
    search_volume = f"~{result['estimated_monthly_searches']:,}/mo (est. from {weeks} wk{'s' if weeks != 1 else ''})"
    trend = [SearchTrendPointOut(period=w["date"], value=w["impressions"]) for w in result.get("weekly_series") or []]
    return _BingVolume(search_volume, trend, result.get("trend_pct"))


@router.get("/search", response_model=KeywordOverviewOut)
async def search_keyword(
    q: str = Query(..., min_length=1),
    country: str | None = Query(None, min_length=3, max_length=3),
    user_id: str = Depends(get_current_user_id_required),
    db: Client = Depends(get_db),
) -> KeywordOverviewOut:
    intent = classify_intent(q)
    # Real volume (Bing) doesn't depend on the user having connected GSC --
    # unlike Search Console, this data isn't scoped to any one site.
    bing = await _bing_search_volume(db, q, country)
    connection = get_gsc_connection(db, user_id=user_id)

    if not connection or not connection.get("selected_property"):
        return KeywordOverviewOut(
            keyword=q, search_intent=intent, search_volume=bing.search_volume,
            search_trend=bing.trend, search_frequency_change_pct=bing.frequency_change_pct, has_gsc_data=False,
        )

    # A single-keyword lookup is targeted, low-frequency, and user-
    # initiated -- queried live against GSC rather than through the bulk
    # per-day cache (which has no country dimension, see gsc_sync.py).
    start_date, end_date = resolve_date_range(_SEARCH_LOOKBACK_RANGE)
    access_token = await get_valid_access_token(db, connection)
    filters = [{"dimension": "query", "operator": "equals", "expression": q}]
    if country:
        filters.append({"dimension": "country", "operator": "equals", "expression": country.lower()})

    rows = await gsc_client.query_search_analytics(
        access_token, connection["selected_property"], start_date=start_date, end_date=end_date,
        dimensions=["page"], filters=filters,
    )
    if not rows:
        return KeywordOverviewOut(
            keyword=q, search_intent=intent, search_volume=bing.search_volume,
            search_trend=bing.trend, search_frequency_change_pct=bing.frequency_change_pct, has_gsc_data=False,
        )

    total_clicks = sum(r.get("clicks", 0) for r in rows)
    total_impressions = sum(r.get("impressions", 0) for r in rows)
    weight = total_impressions or 1
    avg_position = sum(r.get("position", 0) * r.get("impressions", 0) for r in rows) / weight

    return KeywordOverviewOut(
        keyword=q,
        search_intent=intent,
        search_volume=bing.search_volume,
        search_trend=bing.trend,
        search_frequency_change_pct=bing.frequency_change_pct,
        has_gsc_data=True,
        avg_position=round(avg_position, 2),
        clicks=total_clicks,
        impressions=total_impressions,
        ctr=round(total_clicks / total_impressions, 4) if total_impressions else 0.0,
        ranking_pages=[r["keys"][0] for r in rows],
    )


async def _gsc_related_keywords(db: Client, connection: dict | None, q: str) -> list[RelatedKeywordOut]:
    """Real, personal related keywords from the user's own GSC query
    history -- position/clicks/impressions are genuine, per-keyword
    performance data, not available for any other source."""
    if not connection or not connection.get("selected_property"):
        return []
    words = [w.strip(",.%") for w in q.lower().split() if len(w) > 2 and w not in _STOPWORDS]
    if not words:
        return []

    start_date, end_date = resolve_date_range(_SEARCH_LOOKBACK_RANGE)
    await ensure_fresh_data(db, connection, start_date=start_date, end_date=end_date)
    stats = get_gsc_query_stats(
        db, connection_id=connection["id"], property=connection["selected_property"], start_date=start_date, end_date=end_date,
    )
    matches = [s for s in stats if s["query"].lower() != q.lower() and any(w in s["query"].lower() for w in words)]
    aggregated = _aggregate_by_query(matches)[:_RELATED_KEYWORD_LIMIT]
    return [
        RelatedKeywordOut(
            keyword=r.query, search_intent=classify_intent(r.query), position=r.position, clicks=r.clicks,
            impressions=r.impressions, source="search_console",
        )
        for r in aggregated
    ]


def _format_trend_value(value: int | str, *, is_rising: bool) -> str:
    if isinstance(value, str):
        return value  # Already formatted by the source (e.g. "Breakout") -- pass through.
    return f"+{value:,}%" if is_rising else str(value)


@router.get("/related", response_model=RelatedKeywordsOut)
async def get_related_keywords(
    q: str = Query(..., min_length=1), user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db),
) -> RelatedKeywordsOut:
    connection = get_gsc_connection(db, user_id=user_id)
    related = await _gsc_related_keywords(db, connection, q)
    seen = {r.keyword.lower() for r in related} | {q.lower()}

    # Best-effort supplement, not a hard dependency -- works even without
    # a GSC connection, but degrades silently (no items added) if the
    # scraped-Trends upstream is unconfigured, erroring, or rate-limited.
    trends = await trends_related.get_related_queries_cached(db, keyword=q)
    if trends:
        for item in trends["top_queries"][:_TRENDS_TOP_LIMIT]:
            keyword = item["query"]
            if keyword.lower() in seen:
                continue
            seen.add(keyword.lower())
            related.append(RelatedKeywordOut(
                keyword=keyword, search_intent=classify_intent(keyword), source="trends",
                trend_value=_format_trend_value(item["value"], is_rising=False),
            ))
        for item in trends["rising_queries"][:_TRENDS_RISING_LIMIT]:
            keyword = item["query"]
            if keyword.lower() in seen:
                continue
            seen.add(keyword.lower())
            related.append(RelatedKeywordOut(
                keyword=keyword, search_intent=classify_intent(keyword), source="trends", is_rising=True,
                trend_value=_format_trend_value(item["value"], is_rising=True),
            ))

    return RelatedKeywordsOut(keyword=q, related=related[:_RELATED_KEYWORD_LIMIT])


@router.get("/opportunities", response_model=KeywordOpportunitiesOut)
async def get_opportunities(
    range: str = Query("28d"), user_id: str = Depends(get_current_user_id_required), db: Client = Depends(get_db),
) -> KeywordOpportunitiesOut:
    if range not in _VALID_RANGES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"range must be one of {sorted(_VALID_RANGES)}")
    connection = _require_property(db, user_id)
    start_date, end_date = resolve_date_range(range)
    await ensure_fresh_data(db, connection, start_date=start_date, end_date=end_date)

    stats = get_gsc_query_stats(
        db, connection_id=connection["id"], property=connection["selected_property"], start_date=start_date, end_date=end_date,
    )
    rows = _aggregate_by_query(stats)

    def to_item(r: RankingRowOut, position_change: float | None = None) -> OpportunityItemOut:
        return OpportunityItemOut(
            query=r.query, position=r.position, clicks=r.clicks, impressions=r.impressions, ctr=r.ctr, page=r.page,
            position_change=position_change,
        )

    quick_wins = sorted([r for r in rows if 4 <= r.position <= 10], key=lambda r: r.impressions, reverse=True)
    striking_distance = sorted([r for r in rows if 11 <= r.position <= 20], key=lambda r: r.impressions, reverse=True)

    # "Expected" CTR for a position is a rough curve, not a real benchmark
    # source -- used only as a relative signal for sorting, not displayed
    # as a number, so it doesn't run afoul of "never fabricate data".
    def expected_ctr(position: float) -> float:
        if position <= 3:
            return 0.15
        if position <= 10:
            return 0.03
        return 0.01

    high_impression_low_ctr = sorted(
        [r for r in rows if r.impressions >= 50 and r.ctr < expected_ctr(r.position)],
        key=lambda r: r.impressions, reverse=True,
    )

    # Improving/declining: compare average position in the first half of
    # the range vs. the second half, using the stored per-day rows.
    midpoint = start_date + (end_date - start_date) / 2
    first_half = [s for s in stats if s["date"] < midpoint.isoformat()]
    second_half = [s for s in stats if s["date"] >= midpoint.isoformat()]
    first_positions = {r.query: r.position for r in _aggregate_by_query(first_half)}
    second_positions = {r.query: r.position for r in _aggregate_by_query(second_half)}

    improving, declining = [], []
    for r in rows:
        before, after = first_positions.get(r.query), second_positions.get(r.query)
        if before is None or after is None:
            continue
        change = before - after  # positive = moved up (lower position number is better)
        if change >= 3:
            improving.append(to_item(r, position_change=round(change, 2)))
        elif change <= -3:
            declining.append(to_item(r, position_change=round(change, 2)))

    improving.sort(key=lambda i: i.position_change or 0, reverse=True)
    declining.sort(key=lambda i: i.position_change or 0)

    return KeywordOpportunitiesOut(
        quick_wins=[to_item(r) for r in quick_wins[:20]],
        striking_distance=[to_item(r) for r in striking_distance[:20]],
        high_impression_low_ctr=[to_item(r) for r in high_impression_low_ctr[:20]],
        improving=improving[:20],
        declining=declining[:20],
    )
