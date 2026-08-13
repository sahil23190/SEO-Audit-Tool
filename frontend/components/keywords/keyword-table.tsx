"use client";

import { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, ExternalLink, Search as SearchIcon } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import type { RankingRow } from "@/lib/api-gsc";
import { cn } from "@/lib/utils";

type SortKey = keyof Pick<RankingRow, "query" | "position" | "clicks" | "impressions" | "ctr">;

const COLUMNS: { key: SortKey; label: string }[] = [
  { key: "query", label: "Keyword" },
  { key: "position", label: "Position" },
  { key: "clicks", label: "Clicks" },
  { key: "impressions", label: "Impressions" },
  { key: "ctr", label: "CTR" },
];

const PAGE_SIZE = 15;

export function KeywordTable({ rows }: { rows: RankingRow[] }) {
  const [query, setQuery] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("impressions");
  const [sortDesc, setSortDesc] = useState(true);
  const [page, setPage] = useState(0);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const base = q ? rows.filter((r) => r.query.toLowerCase().includes(q)) : rows;
    return [...base].sort((a, b) => {
      const diff = typeof a[sortKey] === "string"
        ? (a[sortKey] as string).localeCompare(b[sortKey] as string)
        : (a[sortKey] as number) - (b[sortKey] as number);
      return sortDesc ? -diff : diff;
    });
  }, [rows, query, sortKey, sortDesc]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const paged = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setSortDesc((v) => !v);
    } else {
      setSortKey(key);
      setSortDesc(true);
    }
    setPage(0);
  }

  return (
    <Card>
      <CardHeader className="flex-col items-stretch gap-3 space-y-0 sm:flex-row sm:items-center sm:justify-between">
        <CardTitle className="text-base">Ranking Keywords</CardTitle>
        <div className="relative w-full sm:w-56">
          <SearchIcon className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-foreground/40" />
          <Input
            value={query}
            onChange={(e) => { setQuery(e.target.value); setPage(0); }}
            placeholder="Filter keywords..."
            className="h-9 pl-8 text-sm"
          />
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        {rows.length === 0 ? (
          <p className="py-6 text-center text-sm text-foreground/50">No ranking keywords in this date range yet.</p>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs uppercase text-foreground/50">
                    {COLUMNS.map((col) => (
                      <th key={col.key} className="py-2 pr-4 font-medium">
                        <button
                          type="button"
                          onClick={() => toggleSort(col.key)}
                          className="flex items-center gap-1 hover:text-foreground"
                        >
                          {col.label}
                          {sortKey === col.key
                            ? (sortDesc ? <ArrowDown className="h-3 w-3" /> : <ArrowUp className="h-3 w-3" />)
                            : <ArrowUpDown className="h-3 w-3 opacity-40" />}
                        </button>
                      </th>
                    ))}
                    <th className="py-2 pr-4 font-medium">Ranking URL</th>
                  </tr>
                </thead>
                <tbody>
                  {paged.map((row) => (
                    <tr key={row.query} className="border-b border-border/60 last:border-0">
                      <td className="max-w-[240px] truncate py-2 pr-4">{row.query}</td>
                      <td className="py-2 pr-4">{row.position.toFixed(1)}</td>
                      <td className="py-2 pr-4">{row.clicks.toLocaleString()}</td>
                      <td className="py-2 pr-4">{row.impressions.toLocaleString()}</td>
                      <td className="py-2 pr-4">{(row.ctr * 100).toFixed(1)}%</td>
                      <td className="max-w-[200px] py-2 pr-4">
                        {row.page ? (
                          <a
                            href={row.page}
                            target="_blank"
                            rel="noreferrer"
                            className="flex items-center gap-1 truncate text-primary hover:underline"
                          >
                            <span className="truncate">{new URL(row.page).pathname || "/"}</span>
                            <ExternalLink className="h-3 w-3 shrink-0" />
                          </a>
                        ) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {totalPages > 1 && (
              <div className="mt-4 flex items-center justify-between text-xs text-foreground/60">
                <span>Page {page + 1} of {totalPages} ({filtered.length} keywords)</span>
                <div className="flex gap-1">
                  <button
                    type="button"
                    disabled={page === 0}
                    onClick={() => setPage((p) => Math.max(0, p - 1))}
                    className={cn("rounded-full border border-border px-3 py-1", page === 0 ? "opacity-40" : "hover:bg-white/5")}
                  >
                    Prev
                  </button>
                  <button
                    type="button"
                    disabled={page >= totalPages - 1}
                    onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                    className={cn("rounded-full border border-border px-3 py-1", page >= totalPages - 1 ? "opacity-40" : "hover:bg-white/5")}
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
