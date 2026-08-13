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


# Search Volume/CPC/Keyword Difficulty are always "Unavailable" in this
# phase -- there is no free, official API for arbitrary-keyword volume
# data (see the Keyword Research plan's Context section). Never fabricated.
# search_trend/search_frequency_change_pct ARE real when present -- derived
# from Bing Webmaster's own weekly search-volume buckets (see
# app/services/bing_keywords.py's compute_trend_pct), not estimates of
# anything Bing doesn't actually report. None/[] when Bing has no data.
class KeywordOverviewOut(BaseModel):
    keyword: str
    search_intent: str
    search_volume: str = "Unavailable"
    cpc: str = "Unavailable"
    keyword_difficulty: str = "Unavailable"
    search_trend: list[SearchTrendPointOut] = []
    search_frequency_change_pct: float | None = None
    has_gsc_data: bool
    avg_position: float | None = None
    clicks: int | None = None
    impressions: int | None = None
    ctr: float | None = None
    ranking_pages: list[str] = []


class RelatedKeywordOut(BaseModel):
    keyword: str
    search_intent: str
    search_volume: str = "Unavailable"
    position: float | None = None
    clicks: int | None = None
    impressions: int | None = None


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
