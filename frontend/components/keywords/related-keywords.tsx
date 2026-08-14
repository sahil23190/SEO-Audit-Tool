"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { RelatedKeyword } from "@/lib/api-gsc";

/** Relative-popularity score (0-100) for "top" trends items only -- drives
 * the popularity bar. Rising items use a percentage, not this scale, so
 * they don't get one. */
function popularityScore(item: RelatedKeyword): number | null {
  if (item.source !== "trends" || item.is_rising || item.trend_value === null) return null;
  const n = Number(item.trend_value);
  return Number.isFinite(n) ? Math.max(0, Math.min(n, 100)) : null;
}

function CopyButton({ keyword }: { keyword: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy(e: React.MouseEvent) {
    e.stopPropagation();
    await navigator.clipboard.writeText(keyword);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <button
      type="button"
      onClick={handleCopy}
      aria-label={`Copy "${keyword}"`}
      className="shrink-0 rounded p-0.5 text-foreground/30 opacity-0 transition-opacity hover:text-foreground focus-visible:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary group-hover:opacity-100"
    >
      {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
    </button>
  );
}

function KeywordRow({ item, onSelectKeyword }: { item: RelatedKeyword; onSelectKeyword?: (keyword: string) => void }) {
  const popularity = popularityScore(item);

  return (
    <div className="group rounded-lg border border-border bg-white/[0.02] px-3 py-2.5 transition-colors hover:border-white/15 hover:bg-white/[0.05]">
      <div className="flex flex-wrap items-start justify-between gap-x-3 gap-y-2">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1">
            {onSelectKeyword ? (
              <button
                type="button"
                onClick={() => onSelectKeyword(item.keyword)}
                className="truncate rounded text-left text-sm font-medium text-foreground hover:text-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                title={`Search "${item.keyword}"`}
              >
                {item.keyword}
              </button>
            ) : (
              <p className="truncate text-sm font-medium">{item.keyword}</p>
            )}
            <CopyButton keyword={item.keyword} />
          </div>

          {item.source === "search_console" && (
            <p className="mt-0.5 text-xs text-foreground/50">
              Volume: {item.search_volume}
              {item.position !== null && ` · Position ${item.position.toFixed(1)}`}
              {item.clicks !== null && ` · ${item.clicks} clicks`}
            </p>
          )}

          {popularity !== null && (
            <div className="mt-1.5 flex items-center gap-2">
              <span className="shrink-0 text-xs text-foreground/50">Popularity {popularity}/100</span>
              <div className="h-1 w-full max-w-[120px] overflow-hidden rounded-full bg-white/[0.06]">
                <div className="h-full rounded-full bg-primary/70" style={{ width: `${popularity}%` }} />
              </div>
            </div>
          )}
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

export function RelatedKeywords({
  related, onSelectKeyword,
}: {
  related: RelatedKeyword[];
  onSelectKeyword?: (keyword: string) => void;
}) {
  const rising = related.filter((r) => r.is_rising);
  const rest = related.filter((r) => !r.is_rising);

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">Related Keywords</CardTitle>
        <p className="text-xs font-normal text-foreground/50">Keyword opportunities related to your search</p>
      </CardHeader>
      <CardContent className="pt-0">
        {related.length === 0 ? (
          <p className="py-4 text-sm text-foreground/50">No related keywords found for this term yet.</p>
        ) : (
          <div className="flex flex-col gap-5">
            {rising.length > 0 && (
              <div>
                <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-emerald-400">
                  <span aria-hidden>🔥</span> Rising
                </p>
                <div className="flex flex-col gap-2">
                  {rising.map((item) => (
                    <KeywordRow key={item.keyword} item={item} onSelectKeyword={onSelectKeyword} />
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
                    <KeywordRow key={item.keyword} item={item} onSelectKeyword={onSelectKeyword} />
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
