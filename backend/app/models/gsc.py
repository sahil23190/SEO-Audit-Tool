from datetime import date, datetime

from pydantic import BaseModel


class GscStatusOut(BaseModel):
    connected: bool
    selected_property: str | None = None
    last_synced_at: datetime | None = None


class GscPropertyOut(BaseModel):
    site_url: str
    permission_level: str


class GscPropertiesOut(BaseModel):
    properties: list[GscPropertyOut]


class GscConnectUrlOut(BaseModel):
    authorize_url: str


class RankingRowOut(BaseModel):
    query: str
    position: float
    clicks: int
    impressions: int
    ctr: float
    page: str


class KeywordPerformanceOut(BaseModel):
    range: str
    data_current_through: date
    total_clicks: int
    total_impressions: int
    avg_ctr: float
    avg_position: float | None = None
    rows: list[RankingRowOut]


class SearchTrendPointOut(BaseModel):
    period: str
    value: int


# Search Volume defaults to "Unavailable" until a real source resolves it
# (see app/services/bing_keywords.py) -- never fabricated. CPC and a
# competition/difficulty score have no free, official data source at all,
# so those fields were removed rather than left as permanent "Unavailable"
# placeholders (see the Keyword Research plan's Context section for why
# there's no v1 path to real CPC/competition data).
# search_trend/search_frequency_change_pct ARE real when present -- derived
# from real weekly search-volume buckets (see
# app/services/bing_keywords.py's compute_trend_pct), not estimates of
# anything the source doesn't actually report. None/[] when unavailable.
class KeywordOverviewOut(BaseModel):
    keyword: str
    search_intent: str
    search_volume: str = "Unavailable"
    search_trend: list[SearchTrendPointOut] = []
    search_frequency_change_pct: float | None = None
    has_gsc_data: bool
    avg_position: float | None = None
    clicks: int | None = None
    impressions: int | None = None
    ctr: float | None = None
    ranking_pages: list[str] = []


# source distinguishes real personal performance data ("search_console",
# from the user's own connected property) from public suggestion data
# ("trends", see app/services/trends_related.py) -- the latter never has
# position/clicks/impressions since those are inherently personal. Its
# real "value" IS surfaced (trend_value) rather than dropped: a 0-100
# relative-popularity score for top_queries, a percent-change string
# (e.g. "+250%", sometimes "Breakout") for rising_queries -- passed
# through as-is from the source, not reformatted or estimated.
class RelatedKeywordOut(BaseModel):
    keyword: str
    search_intent: str
    search_volume: str = "Unavailable"
    position: float | None = None
    clicks: int | None = None
    impressions: int | None = None
    source: str = "search_console"
    is_rising: bool = False
    trend_value: str | None = None


class RelatedKeywordsOut(BaseModel):
    keyword: str
    related: list[RelatedKeywordOut]


class OpportunityItemOut(BaseModel):
    query: str
    position: float
    clicks: int
    impressions: int
    ctr: float
    page: str
    position_change: float | None = None


class KeywordOpportunitiesOut(BaseModel):
    quick_wins: list[OpportunityItemOut]
    striking_distance: list[OpportunityItemOut]
    high_impression_low_ctr: list[OpportunityItemOut]
    improving: list[OpportunityItemOut]
    declining: list[OpportunityItemOut]
