import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { RelatedKeyword } from "@/lib/api-gsc";

export function RelatedKeywords({ related }: { related: RelatedKeyword[] }) {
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
          <div className="flex flex-col gap-2">
            {related.map((item) => (
              <div
                key={item.keyword}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border bg-white/[0.02] px-3 py-2"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium">{item.keyword}</p>
                  {item.source === "search_console" ? (
                    <p className="text-xs text-foreground/50">
                      Volume: {item.search_volume}
                      {item.position !== null && ` · Position ${item.position.toFixed(1)}`}
                      {item.clicks !== null && ` · ${item.clicks} clicks`}
                    </p>
                  ) : (
                    item.trend_value !== null && (
                      <p className="text-xs text-foreground/50">
                        {item.is_rising ? `Rising interest: ${item.trend_value}` : `Relative popularity: ${item.trend_value}`}
                      </p>
                    )
                  )}
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  {item.is_rising && (
                    <Badge variant="success">Rising{item.trend_value !== null ? ` ${item.trend_value}` : ""}</Badge>
                  )}
                  <Badge variant="neutral">{item.search_intent}</Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
