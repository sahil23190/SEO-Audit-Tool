import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { KeywordOverview as KeywordOverviewData } from "@/lib/api-gsc";

const INTENT_VARIANT: Record<string, "default" | "success" | "warning" | "danger" | "neutral"> = {
  informational: "default",
  commercial: "warning",
  transactional: "success",
  navigational: "neutral",
};

function Metric({ label, value, small }: { label: string; value: React.ReactNode; small?: boolean }) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border border-border bg-white/[0.02] px-4 py-3">
      <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/50">{label}</span>
      <span className={small ? "text-sm font-semibold leading-snug" : "text-lg font-bold"}>{value}</span>
    </div>
  );
}

/** Real values ("~2,600/mo (Bing, est. from 8 wks)") render as normal
 * text; "Unavailable" stays muted so it visually reads as absent data. */
function SourcedMetric({ label, value }: { label: string; value: string }) {
  const unavailable = value === "Unavailable";
  return (
    <Metric
      label={label}
      small={!unavailable}
      value={<span className={unavailable ? "text-foreground/40" : undefined}>{value}</span>}
    />
  );
}

/** Recent-half vs. earlier-half change in Bing's real weekly search volume
 * (see bing_keywords.py's compute_trend_pct) -- omitted entirely rather
 * than shown as "Unavailable" when there isn't enough history yet, since
 * this is a bonus signal rather than a promised field. */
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
    <div className="flex h-16 items-end gap-[3px]">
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
  return (
    <Card>
      <CardContent className="pt-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold">&quot;{data.keyword}&quot;</h2>
          <Badge variant={INTENT_VARIANT[data.search_intent] ?? "default"}>
            {data.search_intent.charAt(0).toUpperCase() + data.search_intent.slice(1)} intent
          </Badge>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div className="flex flex-col gap-1 rounded-xl border border-border bg-white/[0.02] px-4 py-3">
            <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/50">Search Volume</span>
            <div className="flex flex-wrap items-center gap-2">
              <span className={data.search_volume === "Unavailable" ? "text-sm text-foreground/40" : "text-sm font-semibold leading-snug"}>
                {data.search_volume}
              </span>
              {data.search_frequency_change_pct !== null && (
                <FrequencyChangeBadge pct={data.search_frequency_change_pct} />
              )}
            </div>
          </div>
          <SourcedMetric label="Keyword Difficulty (Competition)" value={data.keyword_difficulty} />
          <SourcedMetric label="CPC (Top of Page Bid)" value={data.cpc} />
        </div>

        {data.search_trend.length > 0 && (
          <div className="mt-4 rounded-xl border border-border bg-white/[0.02] px-4 py-3">
            <span className="text-[11px] font-medium uppercase tracking-wide text-foreground/50">
              Search Trend (Bing, weekly)
            </span>
            <div className="mt-2">
              <TrendSparkline trend={data.search_trend} />
            </div>
          </div>
        )}

        {!data.has_gsc_data && (
          <p className="mt-4 text-xs text-foreground/50">
            No data for this keyword yet in your connected property&apos;s Search Console history.
          </p>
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
