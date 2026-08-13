import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { RelatedKeyword } from "@/lib/api-gsc";

/** Relative-popularity score (0-100) for "top" trends items only -- drives
 * a subtle background bar. Rising items use a percentage, not this scale,
 * so they don't get one. */
function popularityScore(item: RelatedKeyword): number | null {
  if (item.source !== "trends" || item.is_rising || item.trend_value === null) return null;
  const n = Number(item.trend_value);
  return Number.isFinite(n) ? Math.max(0, Math.min(n, 100)) : null;
}

function KeywordRow({ item }: { item: RelatedKeyword }) {
  const popularity = popularityScore(item);
  return (
    <div className="group relative overflow-hidden rounded-lg border border-border bg-white/[0.02] px-3 py-2.5 transition-colors hover:border-white/15 hover:bg-white/[0.05]">
      {popularity !== null && (
        <div
          aria-hidden
          className="absolute inset-y-0 left-0 bg-primary/10 transition-all"
          style={{ width: `${popularity}%` }}
        />
      )}
      <div className="relative flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-sm font-medium">{item.keyword}</p>
          {item.source === "search_console" && (
            <p className="text-xs text-foreground/50">
              Volume: {item.search_volume}
              {item.position !== null && ` · Position ${item.position.toFixed(1)}`}
              {item.clicks !== null && ` · ${item.clicks} clicks`}
            </p>
          )}
          {popularity !== null && <p className="text-xs text-foreground/50">Popularity {popularity}/100</p>}
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          {item.is_rising && (
            <Badge variant="success">▲{item.trend_value !== null ? ` ${item.trend_value}` : ""}</Badge>
          )}
          <Badge variant="neutral">{item.search_intent}</Badge>
        </div>
      </div>
    </div>
  );
}

export function RelatedKeywords({ related }: { related: RelatedKeyword[] }) {
  const rising = related.filter((r) => r.is_rising);
  const rest = related.filter((r) => !r.is_rising);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Related Keywords</CardTitle>
      </CardHeader>
      <CardContent className="pt-0">
        {related.length === 0 ? (
          <p className="py-4 text-sm text-foreground/50">
            No related keyword suggestions found for this term yet.
          </p>
        ) : (
          <div className="flex flex-col gap-5">
            {rising.length > 0 && (
              <div>
                <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-emerald-400">
                  <span aria-hidden>🔥</span> Rising
                </p>
                <div className="flex flex-col gap-2">
                  {rising.map((item) => (
                    <KeywordRow key={item.keyword} item={item} />
                  ))}
                </div>
              </div>
            )}
            {rest.length > 0 && (
              <div>
                {rising.length > 0 && (
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-foreground/50">
                    Popular Searches
                  </p>
                )}
                <div className="flex flex-col gap-2">
                  {rest.map((item) => (
                    <KeywordRow key={item.keyword} item={item} />
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
