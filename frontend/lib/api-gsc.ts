import { apiFetch } from "@/lib/api";

export type DateRange = "7d" | "28d" | "3m" | "6m";
export type SearchIntent = "informational" | "commercial" | "transactional" | "navigational";

export interface GscStatus {
  connected: boolean;
  selected_property: string | null;
  last_synced_at: string | null;
}

export interface GscProperty {
  site_url: string;
  permission_level: string;
}

export interface RankingRow {
  query: string;
  position: number;
  clicks: number;
  impressions: number;
  ctr: number;
  page: string;
}

export interface KeywordPerformance {
  range: DateRange;
  data_current_through: string;
  total_clicks: number;
  total_impressions: number;
  avg_ctr: number;
  avg_position: number | null;
  rows: RankingRow[];
}

export interface SearchTrendPoint {
  period: string;
  value: number;
}

export interface KeywordOverview {
  keyword: string;
  search_intent: SearchIntent;
  search_volume: string;
  search_trend: SearchTrendPoint[];
  search_frequency_change_pct: number | null;
  has_gsc_data: boolean;
  avg_position: number | null;
  clicks: number | null;
  impressions: number | null;
  ctr: number | null;
  ranking_pages: string[];
}

export interface RelatedKeyword {
  keyword: string;
  search_intent: SearchIntent;
  search_volume: string;
  position: number | null;
  clicks: number | null;
  impressions: number | null;
  source: "search_console" | "trends";
  is_rising: boolean;
  trend_value: string | null;
}

export interface OpportunityItem {
  query: string;
  position: number;
  clicks: number;
  impressions: number;
  ctr: number;
  page: string;
  position_change: number | null;
}

export interface KeywordOpportunities {
  quick_wins: OpportunityItem[];
  striking_distance: OpportunityItem[];
  high_impression_low_ctr: OpportunityItem[];
  improving: OpportunityItem[];
  declining: OpportunityItem[];
}

async function json<T>(response: Response, errorMessage: string): Promise<T> {
  if (!response.ok) {
    if (response.status === 409) {
      const body = await response.json().catch(() => null);
      throw new GscNotConnectedError(body?.detail ?? errorMessage);
    }
    throw new Error(`${errorMessage}: ${response.status}`);
  }
  return response.json();
}

/** Thrown when a route needs a connected + property-selected Search
 * Console account and the user hasn't set one up yet -- callers show the
 * "Connect Google Search Console" CTA instead of a generic error. */
export class GscNotConnectedError extends Error {}

export async function getGscStatus(): Promise<GscStatus> {
  return json(await apiFetch("/gsc/status"), "Failed to fetch Search Console status");
}

export async function connectGsc(): Promise<{ authorize_url: string }> {
  return json(await apiFetch("/gsc/connect"), "Failed to start Search Console connection");
}

export async function getGscProperties(): Promise<GscProperty[]> {
  const data = await json<{ properties: GscProperty[] }>(await apiFetch("/gsc/properties"), "Failed to fetch properties");
  return data.properties;
}

export async function selectGscProperty(property: string): Promise<GscStatus> {
  return json(
    await apiFetch("/gsc/select-property", { method: "POST", body: JSON.stringify({ property }) }),
    "Failed to select property",
  );
}

export async function disconnectGsc(): Promise<void> {
  const response = await apiFetch("/gsc/disconnect", { method: "POST" });
  if (!response.ok) throw new Error(`Failed to disconnect: ${response.status}`);
}

export async function getKeywordPerformance(range: DateRange): Promise<KeywordPerformance> {
  return json(await apiFetch(`/keywords/performance?range=${range}`), "Failed to fetch search performance");
}

export async function searchKeyword(q: string, country?: string): Promise<KeywordOverview> {
  const params = new URLSearchParams({ q });
  if (country) params.set("country", country);
  return json(await apiFetch(`/keywords/search?${params}`), "Failed to search keyword");
}

export async function getRelatedKeywords(q: string): Promise<RelatedKeyword[]> {
  const data = await json<{ keyword: string; related: RelatedKeyword[] }>(
    await apiFetch(`/keywords/related?q=${encodeURIComponent(q)}`), "Failed to fetch related keywords",
  );
  return data.related;
}

export async function getKeywordOpportunities(range: DateRange): Promise<KeywordOpportunities> {
  return json(await apiFetch(`/keywords/opportunities?range=${range}`), "Failed to fetch keyword opportunities");
}
