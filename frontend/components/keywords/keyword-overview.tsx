import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { KeywordOverview as KeywordOverviewData } from "@/lib/api-gsc";

const INTENT_VARIANT: Record<string, "default" | "success" | "warning" | "danger" | "neutral"> = {
  informational: "default",
  commercial: "warning",
  transactional: "success",
  navigational: "neutral",
};

/** search_volume arrives as one pre-formatted string from the backend,
 * e.g. "~1,331/mo (est. from 26 wks)" -- split purely for display so the
 * number reads as the dominant figure and the estimate note stays small/
 * muted, without touching the underlying value. */
function splitVolumeText(text: string): { main: string; note: string | null } {
  const match = text.match(/^(.*?)\s*\(([^)]+)\)\s*$/);
  return match ? { main: match[1], note: match[2] } : { main: text, note: null };
}

/** Recent-half vs. earlier-half change in real weekly search volume (see
 * bing_keywords.py's compute_trend_pct) -- omitted entirely rather than
 * shown as "Unavailable" when there isn't enough history yet, since this
 * is a bonus signal rather than a promised field. */
function FrequencyChangeBadge({ pct }: { pct: number }) {
  const up = pct >= 0;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${
        up ? "bg-emerald-500/10 text-emerald-400" : "bg-red-500/10 text-red-400"
      }`}
    >
      {up ? "↑" : "↓"} {Math.abs(pct).toFixed(0)}%
    </span>
  );
}

/** Minimal dependency-free bar sparkline of Bing's real weekly search
 * volume -- no chart library needed for ~10-30 bars. */
function TrendSparkline({ trend }: { trend: KeywordOverviewData["search_trend"] }) {
  const max = Math.max(...trend.map((t) => t.value), 1);
  return (
    <div
      role="img"
      aria-label={`Weekly search interest trend, ${trend.length} weeks, ranging from ${Math.min(...trend.map((t) => t.value))} to ${max}`}
      className="flex h-20 items-end gap-[3px] border-b border-white/10 pb-px"
    >
      {trend.map((point) => (
        <div
          key={point.period}
          title={`${point.period}: ${point.value.toLocaleString()}`}
          className="min-w-[3px] flex-1 rounded-t-sm bg-amber-400/80"
          style={{ height: `${Math.max((point.value / max) * 100, 4)}%` }}
        />
      ))}
    </div>
  );
}

export function KeywordOverview({ data }: { data: KeywordOverviewData }) {
  const volume = splitVolumeText(data.search_volume);
  const volumeUnavailable = data.search_volume === "Unavailable";

  return (
    <Card>
      <CardContent className="pt-6">
        <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
          <h2 className="min-w-0 break-words text-xl font-bold">&quot;{data.keyword}&quot;</h2>
          <Badge variant={INTENT_VARIANT[data.search_intent] ?? "default"} className="shrink-0">
            {data.search_intent.charAt(0).toUpperCase() + data.search_intent.slice(1)} intent
          </Badge>
        </div>

        <div className="flex flex-col gap-1.5 rounded-xl border border-border bg-white/[0.02] px-4 py-3.5">
          <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/50">Search Volume</span>
          {volumeUnavailable ? (
            <span className="text-sm text-foreground/40">Unavailable</span>
          ) : (
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className="text-2xl font-bold leading-none">{volume.main}</span>
              {volume.note && <span className="text-xs text-foreground/45">{volume.note}</span>}
              {data.search_frequency_change_pct !== null && (
                <FrequencyChangeBadge pct={data.search_frequency_change_pct} />
              )}
            </div>
          )}
        </div>

        {data.search_trend.length > 0 && (
          <div className="mt-4 rounded-xl border border-border bg-white/[0.02] px-4 py-4">
            <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/50">
              Search Trend (weekly)
            </span>
            <div className="mt-3">
              <TrendSparkline trend={data.search_trend} />
            </div>
          </div>
        )}

        {!data.has_gsc_data && (
          <div className="mt-4 rounded-xl border border-border/60 bg-white/[0.015] px-4 py-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-foreground/40">Search Console history</p>
            <p className="mt-1 text-xs leading-relaxed text-foreground/55">
              No data for this keyword yet in your connected property&apos;s Search Console history.
            </p>
          </div>
        )}

        {data.ranking_pages.length > 0 && (
          <div className="mt-4">
            <p className="mb-1.5 text-xs font-medium uppercase text-foreground/50">Ranking pages</p>
            <ul className="flex flex-col gap-1">
              {data.ranking_pages.slice(0, 5).map((page) => (
                <li key={page} className="truncate text-sm text-primary">{page}</li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
