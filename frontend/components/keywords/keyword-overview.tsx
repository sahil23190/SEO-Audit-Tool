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

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <SourcedMetric label="Search Volume" value={data.search_volume} />
          <SourcedMetric label="Keyword Difficulty" value={data.keyword_difficulty} />
          <Metric label="Avg. Position" value={data.avg_position ?? "—"} />
          <Metric label="CTR" value={data.ctr !== null ? `${(data.ctr * 100).toFixed(1)}%` : "—"} />
          <Metric label="Clicks" value={data.clicks ?? "—"} />
          <Metric label="Impressions" value={data.impressions ?? "—"} />
          <SourcedMetric label="CPC" value={data.cpc} />
        </div>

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
